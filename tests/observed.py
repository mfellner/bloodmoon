"""Cross-check single-observation aperture measurements against independent quadrature."""
import argparse
import csv
from hashlib import sha256
import math
from pathlib import Path
import subprocess
import tempfile
import warnings

from astropy.io import fits
from astropy.wcs import WCS, FITSFixedWarning
import numpy as np
from scipy.integrate import quad


def weight(x,y,r):
    # Numerically integrate the height of the disc cut by a unit square.
    # Split the interval where either horizontal edge crosses the circle.
    x,y=abs(x),abs(y)
    if x*x+y*y>(r+1)**2:return 0.
    if (x+.5)**2+(y+.5)**2<=r*r:return 1.
    left,right=x-.5,min(x+.5,r)
    if left>=right:return 0.
    roots=[]
    for edge in [y-.5,y+.5]:
        if abs(edge)<r:
            t=math.sqrt(r*r-edge*edge)
            roots.extend([t,-t])

    def height(t):
        extent=math.sqrt(max(0.,r*r-t*t))
        return max(0.,min(y+.5,extent)-max(y-.5,-extent))
    return quad(height,left,right,points=[p for p in roots if left<p<right],epsabs=1e-11)[0]


def aperture(frames,pos,r):
    margin=3*r
    ix,iy=np.floor(pos+.5).astype(int)
    section=np.s_[iy-margin:iy+margin+1,ix-margin:ix+margin+1]
    d,q,e=[f[section].astype('f8') for f in frames[:3]]
    yy,xx=np.mgrid[-margin:margin+1,-margin:margin+1]
    x,y=xx+(ix-pos[0]),yy+(iy-pos[1])
    d2=x*x+y*y
    ring=(d2>=(2*r)**2)&(d2<=(3*r)**2)
    good=(q==0)&(d<frames[3])&(e>0)
    sky=ring&good
    usable=sky.copy()
    for _ in range(3):
        center=np.median(d[usable])
        sigma=np.median(np.abs(d[usable]-center))*1.4826
        if sigma==0:sigma=np.median(e[usable])
        usable=sky&(np.abs(d-center)<=3.5*sigma)
    level=np.mean(d[usable])
    signal=d-level
    dx=dy=0.
    region=(d2<(1.5*r)**2)&good
    for _ in range(4):
        t2=(x-dx)**2+(y-dy)**2
        w=signal*np.exp(-1.125*t2/r**2)*region
        dx,dy=np.average(x,weights=w),np.average(y,weights=w)
    frac=np.array([[weight(a-dx,b-dy,r) for a,b in zip(u,v)] for u,v in zip(x,y)])
    np.testing.assert_allclose(np.sum(frac),math.pi*r*r,rtol=0,atol=1e-8)
    assert np.all(good[frac>0])
    flux=np.sum(frac*signal)
    variance=np.sum((frac*e)**2)+np.sum(e[usable]**2)*(np.sum(frac)/usable.sum())**2
    moment=((x-dx)**2+(y-dy)**2)*frac*signal
    width=np.sqrt(4*np.log(2)*moment.sum()/flux)
    return dict(x=pos[0],y=pos[1],fwhm=width,centroid_x=pos[0]+dx,centroid_y=pos[1]+dy,
                flux=flux,sky=level,sky_pixels=usable.sum(),masked=(ring&~good).sum(),
                rejected=(sky&~usable).sum(),flux_error=np.sqrt(variance),snr=flux/np.sqrt(variance),
                mag_error=2.5/np.log(10)*np.sqrt(variance)/flux)


def calibration(rows,truth):
    inst=-2.5*np.log10([s['flux'] for s in rows])
    ref=np.isfinite(truth)
    zp=(truth-inst)[ref]
    scale=np.hypot(.02,[s['mag_error'] for s,k in zip(rows,ref) if k])
    z=np.median(zp)
    for _ in range(8):
        w=1/(scale**2*np.maximum(np.abs(zp-z)/(2*scale),1.))
        z=np.average(zp,weights=w)
    use=np.abs(zp-z)<=4*scale
    z=np.average(zp[use],weights=w[use])
    # Scatter is reported independently of the formal propagated zero point uncertainty.
    rms=np.sqrt(np.mean((zp[use]-z)**2))
    se=np.sqrt(np.sum((w[use]*scale[use])**2))/np.sum(w[use])
    roles=np.full(len(rows),'target',dtype='<U12')
    roles[ref]=np.where(use,'reference','outlier')
    for i,row in enumerate(rows):
        row.update(zero_point=z,zero_error=se,rms=rms,mag=inst[i]+z,used=use.sum(),
                   excluded=(~use).sum(),role=roles[i],residual=truth[i]-inst[i]-z if ref[i] else None)


def verify(raw,table,rows,r):
    with table.open() as f:stars=list(csv.DictReader(f))
    assert [s['id'] for s in stars]==[s['id'] for s in rows]
    truth=np.array([np.nan if s['known_mag']=='?' else float(s['known_mag']) for s in stars])
    with fits.open(raw) as f:
        h=f['SCI'].header
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',FITSFixedWarning)
            w=WCS(h)
        pts=w.all_world2pix([[float(s['ra']),float(s['dec'])] for s in stars],0)
        ceiling=min(h['SATURATE'],h.get('MAXLIN',np.inf))
        images=[f[k].data for k in ('SCI','BPM','ERR')]+[ceiling]
        reference=[aperture(images,p,r) for p in pts]
    calibration(reference,truth)
    for actual,expected in zip(rows,reference,strict=True):
        assert float(actual['radius'])==r
        for k,v in expected.items():
            value=actual[k]
            if isinstance(v,str) or v is None:
                assert value==(v or ''),(k,value,v)
            else:
                tolerance=1e-6*abs(v) if k in ('flux','flux_error','snr') else 1e-6
                assert abs(float(value)-v)<=tolerance,(actual['id'],k,value,v)
    return reference


def fixture(folder,variant='valid'):
    rng=np.random.default_rng(216491)
    yy,xx=np.mgrid[:384,:512]
    points=np.array([[45.01,89.22],[107.25,147.45],[190.5,75.2],[312.72,91.54],
                     [360.16,211.0],[162.58,289.82],[427.21,323.79]])
    w=WCS(naxis=2)
    w.wcs.crval=[12.15,-45.42]
    w.wcs.crpix=[256.,192.]
    w.wcs.cdelt=[-.00012,.00012]
    w.wcs.ctype=['RA---TAN','DEC--TAN']
    mag=np.array([13.5,14.4,15.2,15.8,14.5,16.2,17.3])
    d=rng.normal(700,9,xx.shape)
    mask=np.zeros(xx.shape,dtype='u1')
    for i,((x,y),m) in enumerate(zip(points,mag)):
        if variant=='absent' and i==5:continue
        sigma=1.73
        offset=4.5 if variant=='displaced' and i==5 else 0.26
        d+=10**((27-m)/2.5)/(2*math.pi*sigma*sigma)*np.exp(-.5*((xx-x-offset)**2+(yy-y+.43)**2)/sigma**2)
    x,y=np.rint(points[5]).astype(int)
    err=np.sqrt(9**2+np.clip(d-700,0,None))+rng.uniform(-.45,.45,d.shape)
    mask[y,x+13]=8
    d[y,x-14]=12000.
    if variant=='masked':mask[y,x]=4
    if variant=='sky':mask[y-19:y+19,x-19:x+19]=7
    if variant=='saturated':d[y,x]=70000.
    if variant=='error':err[y,x]=-9.
    if variant=='edge':points[0]=[2.2,15.3]
    if variant=='alias':points[1]=points[2]
    scale=1e-11 if variant=='small' else 1.0
    d*=scale
    err*=scale
    h=w.to_header()
    h['WCSERR']=1 if variant=='invalid_wcs' else 0
    h['SATURATE']=60000.*scale
    if variant=='linear':h['MAXLIN']=3000.
    h['BUNIT']='electron/s'
    h['FILTER']='V'
    h['EXPTIME']=60.
    def compressed(data,key):
        return fits.CompImageHDU(data.astype('f4'),name=key,header=h if key=='SCI' else None,
                                 compression_type='RICE_1',quantize_method=1,dither_seed=512)
    cat=fits.BinTableHDU.from_columns([fits.Column(name='FLUX',format='D',array=[1.,2.,3.])],name='CAT')
    bpm=fits.CompImageHDU(mask,name='BPM',compression_type='RICE_1')
    raw=folder/(variant+'.fits.fz')
    table=folder/(variant+'.csv')
    errors=compressed(err,'ERR')
    errors.header['BUNIT']='electron/s^2' if variant=='units' else 'electron/s'
    errors.header['ERRTYPE']='VARIANCE' if variant=='variance' else 'SIGMA'
    fits.HDUList([fits.PrimaryHDU(),compressed(d,'SCI'),cat,bpm,errors]).writeto(raw)
    with fits.open(raw,mode='update',disable_image_compression=True) as f:
        if variant=='conflict':f[1].header.append(('SATURATE',4000.))
        if variant=='astrometry':f[1].header.append(('CRPIX2',215.))
        for image in f:image.add_checksum()
    mag[4]+=.70
    with table.open('x') as out:
        out.write('id,ra,dec,known_mag\n')
        for i,(ra,dec) in enumerate(w.all_pix2world(points,0)):
            out.write(f"S{i+1},{ra},{dec},{mag[i] if i<5 else '?'}\n")
    return raw,table


def trial(cli,folder):
    def run(raw,table,r=6,expected=0):
        proc=subprocess.run([cli,'catalog',raw,table,str(r),'--observation'],capture_output=True,timeout=60)
        assert proc.returncode==expected,(raw.name,table.name,proc.stderr[:160])
        if expected:assert not proc.stdout and proc.stderr
        return proc.stdout
    raw,table=fixture(folder)
    digest=sha256(raw.read_bytes()).digest()
    report=run(raw,table)
    (folder/'expected.csv').write_bytes(report)
    rows=list(csv.DictReader(report.decode().splitlines()))
    assert all([row['check_'+k] for k in ('sci','bpm','err')]==['PASS']*3 for row in rows)
    ref=verify(raw,table,rows,6)
    assert rows[4]['role']=='outlier' and rows[4]['used']=='4'
    assert ref[5]['masked']==1 and ref[5]['rejected']>=1
    assert abs(float(rows[5]['mag'])-16.2)<.03
    print('Exact identifiers, quadrature, sky, noise, reference exclusions and held-out magnitudes verified')
    small,small_table=fixture(folder,'small')
    scaled=run(small,small_table)
    verify(small,small_table,list(csv.DictReader(scaled.decode().splitlines())),6)
    (folder/'small-expected.csv').write_bytes(scaled)
    print('Sub-microcount flux and error retained')
    for label in ('alias','edge','masked','sky','saturated','error','invalid_wcs','absent','displaced','linear','units','variance','conflict','astrometry'):
        bad,bad_table=fixture(folder,label)
        run(bad,bad_table,expected=1)
    lines=table.read_text().splitlines(keepends=True)
    # Removing a target or moving it ahead of the references must not
    # affect any other measurement, weight, role or fitted result.
    for variant,selection in [('no-targets',range(5)),('reordered',[5,0,1,2,3,4,6])]:
        reduced=folder/(variant+'.csv')
        reduced.write_text(lines[0]+''.join(lines[i+1] for i in selection))
        check=list(csv.DictReader(run(raw,reduced).decode().splitlines()))
        assert check==[rows[i] for i in selection]
    print('Independent references unchanged after removing and reordering targets')
    for label,text in [('short',''.join(lines[:3]+lines[6:])),('format','a,b,c\n'),('duplicate',''.join(lines+lines[1:2])),
                       ('unsafe',table.read_text().replace('S1,','=S1,')),('oversize','x'*32769)]:
        path=folder/(label+'.csv')
        path.write_text(text)
        run(raw,path,expected=1)
    for r in (0,2,33):run(raw,table,r,expected=1)
    assert run(raw,table)==report and sha256(raw.read_bytes()).digest()==digest
    print('Rejected compromised stamps, aliases, saturation, masks, absent support and malformed tables. Exact retry.')


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('--keep',type=Path)
    a=arg.parse_args()
    if a.keep:
        a.keep.mkdir()
        trial(a.cli.resolve(),a.keep)
    else:
        with tempfile.TemporaryDirectory() as work:trial(a.cli.resolve(),Path(work))


if __name__=='__main__':main()
