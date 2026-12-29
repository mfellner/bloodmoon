"""Audit public LCO positions independently of the Blood implementation.

Cache only responses for the locked cameras and the public Gaia cone. The
default is offline. Raw measurements are written to a new scratch directory.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import quote,urlencode
import warnings

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time,TimeDelta
from astropy.utils import iers
from astropy.wcs import WCS,FITSFixedWarning
from scipy.signal import correlate2d
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

from apophis import inventory,acquire
from standards import PUBLIC,TRACK,fetch,verified_file,sha,write

iers.conf.auto_download=False
COLUMNS='Source,RA_ICRS,DE_ICRS,e_RA_ICRS,e_DE_ICRS,pmRA,pmDE,e_pmRA,e_pmDE,Plx,RUWE,Gmag'
GAIA={'-source':'I/355/gaiadr3','-c':'132.49 -0.06','-c.rd':0.66,
      '-out.max':10000,'-out':COLUMNS,'Gmag':'<18.5','-sort':'Source'}
GAIA_SHA='58a73d911b0e3cb5d818c5a168cf7c347c9d254dcdfcf1eef0ec9fdacc7f5b74'
API='https://ssd.jpl.nasa.gov/api/horizons.api?'


def gaia_table(raw):
    lines=[line for line in raw.decode().splitlines() if not line.startswith('#') and line.strip()]
    assert len(lines)==4011 and lines[0].split('\t')==COLUMNS.split(',')
    rows=sorted(lines[3:],key=lambda line:int(line.split('\t')[0]))
    assert len({line.split('\t')[0] for line in rows})==4008
    canonical=('\n'.join(lines[:3]+rows)+'\n').encode()
    assert hashlib.sha256(canonical).hexdigest()==GAIA_SHA
    return np.array([[float(s) if s.strip() else np.nan for s in row.split('\t')[1:]] for row in rows])


def catalogue(folder,download):
    limit=2000000
    data=verified_file(folder/'gaia-108.tsv',download,limit,
        lambda:fetch(PUBLIC+urlencode(GAIA),limit,90),gaia_table)
    table=gaia_table(data)
    # Isolate before the magnitude and astrometric cuts. Sky separation
    # here differs negligibly from a tangent plane near zero declination.
    assert np.isfinite(table[:,:2]).all()
    distances,_=cKDTree(table[:,:2]).query(table[:,:2],k=2)
    ok=np.all(np.isfinite(table),axis=1)&(distances[:,1]*3600>15)
    ok&=(table[:,9]<1.4)&(np.abs(table[:,8])<10)
    ok&=(table[:,10]>=12.0)&(table[:,10]<=15.5)
    ok&=(np.max(table[:,[2,3,6,7]],axis=1)<=1.0)
    return table[ok],table


def receive(url):
    # No redirect and no fallback to plaintext or unverified TLS.
    request=['curl','-q','-fsS','--proto','=https','--max-time','90',
             '--max-filesize','1048576',url]
    p=subprocess.run(request,capture_output=True,timeout=95)
    if p.returncode:raise RuntimeError('Horizons request failed',p.returncode)
    return p.stdout


def horizon(folder,camera,rows,site,download,target='99942;'):
    names={'99942;':'99942 Apophis','2024 ON;':'(2024 ON)','2024 MK;':'(2024 MK)'}
    assert target in names
    times=Time([r['DATE_OBS'].rstrip('Z') for r in rows],format='isot',scale='utc')
    mid=times+TimeDelta([r['EXPTIME']/2 for r in rows],format='sec')
    params=dict(COMMAND=target,OBJ_DATA='NO',MAKE_EPHEM='YES',EPHEM_TYPE='OBSERVER',
                CENTER='500@399',TLIST_TYPE='JD',TIME_TYPE='UT',QUANTITIES='1,3,9,36',
                CSV_FORMAT='YES',ANG_FORMAT='DEG',EXTRA_PREC='YES',
                CAL_FORMAT='JD',TIME_DIGITS='FRACSEC',REF_SYSTEM='ICRF')
    if site is not None:
        params.update(CENTER='coord@399',COORD_TYPE='GEODETIC',SITE_COORD=','.join(map(str,site)))
    args={k:f"'{v}'" for k,v in params.items()}
    args.update(format='json',TLIST=' '.join(f"'{jd:.10f}'" for jd in mid.utc.jd))
    url=API+urlencode(args,quote_via=quote)
    name='horizons-'+camera+('' if site is not None else '-geo')+'.json'
    def parse(data):
        j=json.loads(data)
        assert j['signature']['source']=='NASA/JPL Horizons API' and 'error' not in j
        text=j['result']
        assert 'Target body name: '+names[target] in text and 'Center body name: Earth (399)' in text
        orbit=re.search(r'source: (JPL#\d+)',text)[1]
        point=re.search(r'Center geodetic\s*:\s*([^{}]+)\s*\{',text)[1]
        location=list(map(float,point.strip().split(',')))
        if site is not None:location[0]=(location[0]-site[0]+180)%360-180+site[0]
        np.testing.assert_allclose(location,site if site is not None else [0,0,-6378.137],rtol=0,atol=2e-6)
        start,values=text.split('$$SOE')
        header=next(s for s in start.splitlines() if 'JDUT,' in s).replace(' ','').split(',')
        assert header[0].endswith('JDUT') and header[3:11]==[
            'R.A.___(ICRF)','DEC____(ICRF)','dRA*cosD','d(DEC)/dt','APmag','S-brt','RA_3sigma','DEC_3sigma']
        data=values.split('$$EOE')[0].strip().splitlines()
        assert len(data)==len(rows)
        vector=np.array([[float(line.split(',')[i]) for i in [0,3,4,5,6,7,9,10]] for line in data])
        assert np.isfinite(vector).all()
        assert np.max(np.abs(vector[:,0]-mid.utc.jd))*86400<=0.0002
        table_hash=hashlib.sha256(vector.astype('>f8').tobytes()).hexdigest()
        return vector,dict(orbit=orbit,api=j['signature']['version'],data=table_hash)
    original=verified_file(folder/name,download,1048576,lambda:receive(url),parse)
    vector,receipt=parse(original)
    return mid,vector,receipt


def location(header):
    lon,lat,height=(float(header[key]) for key in ['LONGITUD','LATITUDE','HEIGHT'])
    assert -360<=lon<=360 and -90<=lat<=90 and -500<=height<=9000
    return [lon,lat,height/1000]


def secondary_signal(residual,valid,u,v):
    # Positive residual sources away from the fitted center. Masked
    # pixels and the edge need the actual truncated filter norm.
    scores=[]
    x,y=np.mgrid[-7:8,-7:8]
    support=(u*u+v*v>=16)&(u*u+v*v<=81)
    for s in [1,2,3]:
        g=np.exp(-0.5*(x*x+y*y)/(s*s))
        weights=correlate2d(valid.astype(float),g*g,mode='same')
        numerator=correlate2d(residual,g,mode='same')
        scores.append(float(np.max(numerator[support]/np.sqrt(weights[support]))))
    return max(scores)


def fit_peak(z,err,bpm,xy,limit,check_secondary=False):
    """Independent pixel-integrated data compared to a center-sampled model."""
    x,y=xy
    i,j=round(x),round(y)
    if not (10<=i<z.shape[1]-10 and 10<=j<z.shape[0]-10):return 'edge'
    v,u=np.mgrid[j-10:j+11,i-10:i+11]
    data=z[v,u].astype(float)
    sig=err[v,u].astype(float)
    ok=(bpm[v,u]==0)&(sig>0)&np.isfinite(data)&np.isfinite(sig)
    if not np.all(ok[8:13,8:13]) or ok.sum()<400:return 'mask'
    if np.max(data[ok])>=limit:return 'nonlinear'
    sky=np.median(data[ok])
    signal=np.max(data[7:14,7:14][ok[7:14,7:14]])-sky
    if signal<=0:return 'no peak'
    def cost(p):
        a,b,h,sx,sy,rho,c,dx,dy=p
        X,Y=(u-x-a)/sx,(v-y-b)/sy
        g=(X*X+Y*Y-2*rho*X*Y)/(1-rho*rho)
        m=h*np.exp(-0.5*g)+c+dx*(u-x)+dy*(v-y)
        return (m-data)[ok]/sig[ok]
    bounds=([-4,-4,0,.7,.7,-.85,-np.inf,-np.inf,-np.inf],
            [4,4,np.inf,5,5,.85,np.inf,np.inf,np.inf])
    fit=least_squares(cost,[0,0,signal,2,2,0,sky,0,0],bounds=bounds,loss='soft_l1',f_scale=2)
    if not fit.success or np.any(fit.active_mask):return 'fit'
    a,b,h,sx,sy,rho,c,dx,dy=fit.x
    try:se=np.sqrt(np.diag(np.linalg.inv(fit.jac.T@fit.jac)))
    except np.linalg.LinAlgError:return 'singular'
    if not np.all(np.isfinite(se)) or not np.all(se>0):return 'uncertainty'
    width=2.354820045*np.sqrt(sx*sy)*(1-rho*rho)**0.25
    second=None
    if check_secondary:
        residual=np.zeros_like(data)
        residual[ok]=-fit.fun
        second=secondary_signal(residual,ok,u-x-a,v-y-b)
    return dict(x=x+a,y=y+b,dx=a,dy=b,snr=h/se[2],sigma=np.hypot(*se[:2]),secondary=second,
                width=width,sx=sx,sy=sy,rho=rho,amplitude=h,sky=c,chi=np.sum(fit.fun**2)/(ok.sum()-9))


def to_pixel(wcs,ra,dec):
    return np.array(wcs.all_world2pix(ra,dec,0),dtype=float)


def controls(table,mid,wcs,xy,z,err,bpm,limit):
    # Propagate tangent-plane proper motions. Parallax is bounded by
    # selection (<10 mas) and is not included in this approximation.
    dt=mid.tt.jyear-2016.
    a=table[:,0]+dt*table[:,4]/(3.6e6*np.cos(np.deg2rad(table[:,1])))
    d=table[:,1]+dt*table[:,5]/3.6e6
    x,y=to_pixel(wcs,a,d)
    use=(x>20)&(y>20)&(x<z.shape[1]-20)&(y<z.shape[0]-20)&(np.hypot(x-xy[0],y-xy[1])>25)
    chosen=np.flatnonzero(use)
    chosen=chosen[np.argsort(table[chosen,10],kind='stable')[:24]]
    matches=[]
    refused=Counter()
    for i in chosen:
        fit=fit_peak(z,err,bpm,(x[i],y[i]),limit)
        if isinstance(fit,str):refused[fit]+=1
        elif fit['snr']<12:refused['weak']+=1
        else:matches.append(fit)
    report=dict(count=len(matches),tried=len(chosen),refused=dict(refused))
    if matches:
        v=np.array([[p['dx'],p['dy']] for p in matches])
        r=np.linalg.norm(v,axis=1)
        report.update(bias=list(np.median(v,axis=0)),rms=float(np.mean(r*r)**.5),
                      p95=float(np.percentile(r,95)),worst=float(np.max(r)),
                      width=float(np.median([p['width'] for p in matches])))
        # Cross-validation on the stars only. The asteroid contributes
        # neither to this fit nor the leave-one-out residuals.
        x0=np.array([p['x']-p['dx'] for p in matches])
        y0=np.array([p['y']-p['dy'] for p in matches])
        a=(x0-xy[0])/1000
        b=(y0-xy[1])/1000
        design=np.column_stack([np.ones(len(v)),a,b,a*a,a*b,b*b])
        if len(v)>=12 and np.linalg.matrix_rank(design)==6:
            coef=np.linalg.lstsq(design,v,rcond=None)[0]
            cv=[]
            for j in range(len(v)):
                ok=np.arange(len(v))!=j
                other=np.linalg.lstsq(design[ok],v[ok],rcond=None)[0]
                cv.append(float(np.linalg.norm(design[j]@other-v[j])))
            report.update(condition=float(np.linalg.cond(design)),correction=list(coef[0]),
                          leverage=float(np.linalg.norm(np.linalg.pinv(design)[0])),
                          loo_rms=float(np.mean(np.square(cv))**.5),loo_max=max(cv))
    return report


def camera_group(folder,raw,camera,rows,table,download):
    isolated,all_stars=table
    site=location(fits.getheader(raw/rows[0]['filename'],'SCI'))
    mid,topo,local=horizon(folder,camera,rows,site,download)
    _,geo,center=horizon(folder,camera,rows,None,download)
    assert local['orbit']==center['orbit']
    assert np.array_equal(topo[:,0],geo[:,0])
    result=dict(local=local,geocenter=center,frames=[],failures=[])
    wcs0=None
    for i,row in enumerate(rows):
        with fits.open(raw/row['filename']) as f:
            h=f['SCI'].header
            assert location(h)==site and h['INSTRUME']==camera
            assert h['TIMESYS']=='UTC' and h['EXPTIME']==row['EXPTIME']
            assert Time(h['DATE-OBS'],scale='utc')==Time(row['DATE_OBS'].rstrip('Z'),scale='utc')
            assert h['WCSERR']==0 and h['CTYPE1']=='RA---TAN' and h['CTYPE2']=='DEC--TAN'
            z,err,bpm=(f[k].data for k in ('SCI','ERR','BPM'))
            limit=min(h['SATURATE'],h['MAXLIN'])
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',FITSFixedWarning)
                wcs=WCS(h)
            if wcs0 is None:wcs0=wcs
            u,v=topo[i,1:3]
            xy=to_pixel(wcs,u,v)
            sky=to_pixel(wcs0,u,v)
            scale=float(np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix)))*3600)
            field=controls(isolated,mid[i],wcs,xy,z,err,bpm,limit)
            obj=fit_peak(z,err,bpm,xy,limit,True)
            if isinstance(obj,dict):
                obj['distance']=float(np.hypot(obj['dx'],obj['dy']))
            # Keep even stars with no measured motion in this proximity check.
            dt=mid[i].tt.jyear-2016.
            a=all_stars[:,0]+dt*np.nan_to_num(all_stars[:,4])/(3.6e6*np.cos(np.deg2rad(all_stars[:,1])))
            d=all_stars[:,1]+dt*np.nan_to_num(all_stars[:,5])/3.6e6
            separation=np.min(np.hypot(*((to_pixel(wcs,a,d).T-xy).T)))
            parallax=SkyCoord(u,v,unit='deg').separation(SkyCoord(*geo[i,1:3],unit='deg')).arcsec
            record=dict(id=row['id'],seconds=float((mid[i]-mid[0]).sec),predicted=list(xy),
                        in_first=list(sky),parallax=float(parallax),scale=scale,
                        rate=list(topo[i,3:5]),three_sigma=list(topo[i,6:8]),
                        nearest=float(separation),controls=field,target=obj)
            result['frames'].append(record)
            result['failures'].extend(assess(record))
            print(camera,row['id'],field['count'],'controls',round(field.get('rms',-1),3),
                  'target',obj if isinstance(obj,str) else
                  [round(float(obj[k]),3) for k in ['distance','snr','sigma','width','chi']],flush=True)
    return result


def assess(row):
    """Fixed identity requirements, independent of the tracker and stack."""
    issues=[]
    def check(name,ok):
        if not ok:issues.append([row['id'],name])
    f=row['controls']
    obj=row['target']
    check('control support',f['count']>=12)
    check('control geometry',f.get('condition',np.inf)<=100 and f.get('leverage',np.inf)<=1)
    check('control accuracy',f.get('loo_rms',np.inf)<=.5 and f.get('loo_max',np.inf)<=1)
    check('nearby star',row['nearest']>=12)
    check('ephemeris uncertainty',np.linalg.norm(row['three_sigma'])<=.1)
    if isinstance(obj,str):
        check('target '+obj,False)
        return issues
    check('signal',obj['snr']>=8 and obj['sigma']<=.4)
    check('secondary source',obj['secondary']<6)
    check('profile',obj['chi']<=3 and 'width' in f and 0.6<=obj['width']/f['width']<=1.7)
    if 'correction' in f:
        delta=np.array([obj['dx'],obj['dy']])-f['correction']
        obj['corrected_distance']=float(np.linalg.norm(delta))
        check('identity',obj['corrected_distance']<=1.5)
    else:check('identity',False)
    return issues


def stats(a):
    v=np.asarray(a)
    return dict(n=len(v),minimum=float(np.min(v)),median=float(np.median(v)),rms=float(np.mean(v*v)**.5),
                p95=float(np.percentile(v,95)),maximum=float(np.max(v)))


def summary(report):
    frames=report['frames']
    cols=lambda key:np.array([f[key] for f in frames])
    e=cols('predicted')
    s=cols('in_first')
    fields=[r['controls'] for r in frames]
    out=dict(topocentric=report['local'],geocentric=report['geocenter'],
             failures=report['failures'],frames=len(frames),seconds=frames[-1]['seconds'],
             stellar_fits=sum(f['count'] for f in fields),stellar_candidates=sum(f['tried'] for f in fields),
             sky_delta=list(s[-1]-s[0]),pointing_delta=list((e-s)[-1]),
             sky_span=float(np.linalg.norm(s[-1]-s[0])),
             nearest=stats(cols('nearest')),parallax=stats(cols('parallax')),
             angular_scale=stats(cols('scale')))
    for key in ['rms','loo_rms','loo_max','width','condition','leverage']:
        values=[p[key] for p in fields if key in p]
        if values:out['controls_'+key]=stats(values)
    targets=[f['target'] for f in frames if isinstance(f['target'],dict)]
    for key in ['snr','sigma','distance','corrected_distance','width','chi','secondary']:
        values=[p[key] for p in targets if key in p]
        if values:out['target_'+key]=stats(values)
    if len(targets)==len(frames):
        xy=np.array([[p['x'],p['y']] for p in targets])
        out['measured_delta']=list(xy[-1]-xy[0])
        out['measured_span']=float(np.linalg.norm(xy[-1]-xy[0]))
    return out


def self_test():
    v,u=np.mgrid[:48,:48]
    target=50*np.exp(-0.5*((u-23.4)**2+(v-24.1)**2)/2.1**2)
    err=np.ones_like(target)
    bpm=np.zeros_like(target)
    def trial(img):return fit_peak(img,err,bpm,(23,24),100,True)
    clean=trial(target)
    np.testing.assert_allclose([clean['x'],clean['y']],[23.4,24.1],atol=1.e-6,rtol=0)
    assert clean['secondary']<1.e-5
    blend=trial(target+9*np.exp(-0.5*((u-30)**2+(v-26)**2)/1.8**2))
    assert blend['secondary']>6
    assert trial(target*3)=='nonlinear'
    bpm[24,23]=1
    assert trial(target)=='mask'
    assert fit_peak(target,err,bpm,(8,20),100)=='edge'


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for name in ['raw','cache','output']:arg.add_argument(name,type=Path)
    arg.add_argument('--fetch',action='store_true',help='Only public catalogue and ephemeris queries')
    arg.add_argument('--split',choices=['development','validation'],default='development')
    arg.add_argument('--receipts',type=Path)
    a=arg.parse_args()
    self_test()
    a.cache.mkdir(exist_ok=True)
    a.output.mkdir()
    cameras=inventory(a.split)
    listed=TRACK/f'apophis-{a.split}.json'
    receipts=json.loads((a.receipts or listed).read_bytes())
    if listed.exists():assert receipts==json.loads(listed.read_bytes())
    rows=[row for seq in cameras.values() for row in seq]
    for row,r in zip(rows,receipts,strict=True):assert acquire(a.raw,row,False)==r
    table=catalogue(a.cache,a.fetch)
    results,metrics={},{}
    for k,seq in cameras.items():
        result=camera_group(a.cache,a.raw,k,seq,table,a.fetch)
        assert len(result['frames'])==len(seq)
        results[k]=result
        metrics[k]=summary(result)
    for row,r in zip(rows,receipts,strict=True):assert sha(a.raw/row['filename'])==r['sha256']
    write(a.output,'positions',results)
    write(a.output,'metrics',metrics)
    saved=TRACK/f'apophis-{a.split}-positions.json'
    if saved.is_file():
        expected=json.loads(saved.read_bytes())
        for camera,item in metrics.items():
            for kind in ['topocentric','geocentric']:
                assert item[kind]==expected[camera][kind],(camera,kind,'ephemeris changed')
    problems=[err for m in metrics.values() for err in m['failures']]
    print(len(rows),'frames,',len(problems),'reference failures')
    assert not problems,problems


if __name__=='__main__':main()
