"""Evaluate the Blood plate fit on HST 11928. See tracking/omega-centauri.md."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import warnings

from astropy.io import fits
from astropy.time import Time
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

MANIFEST=Path(__file__).resolve().parents[1]/"tracking/omega-centauri.json"
ROOT="https://mast.stsci.edu/api/v0.1/Download/file?uri=mast:HST/product/"
ASTROMETRY="https://zenodo.org/records/11104046/files/astrometry.fits?download=1"
CATALOG_SHA="88dc753b9ee4c9a11477b55cd16d4355994bf10621668af73b923356c7fd01b5"
GAIA_QUERY="SELECT TOP 50000 source_id,ra,dec,ref_epoch,pmra,pmdec,ra_error,dec_error,pmra_error,pmdec_error,ruwe,phot_g_mean_mag FROM gaiadr3.gaia_source WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',201.688,-47.48,0.055)) AND pmra IS NOT NULL AND pmdec IS NOT NULL AND phot_g_mean_mag<19 AND ruwe<1.4 ORDER BY source_id"
# Median motion of the 527 Gaia DR3 sources returned by that query, mas/year.
BULK=(-3.2727967306238863,-6.648576330440774)


def sha(path):
    digest=hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda:stream.read(2**20),b""):
            digest.update(chunk)
    return digest.hexdigest()


def verified(path,expected,url,fetch):
    if not path.exists() and fetch:
        part=path.with_name(path.name+".part")
        with part.open("xb") as f:
            subprocess.run(["curl","--fail","--silent","--location","--proto","=https",
                            "--proto-redir","=https","--max-time","1200",url],
                           stdout=f,check=True)
        assert sha(part)==expected
        part.chmod(0o400)
        path.hardlink_to(part)
        part.unlink()
    assert sha(path)==expected,path.name


def load_catalog(path):
    with fits.open(path,memmap=True) as hd:
        a=hd[1].data
        selected=(np.abs(a['RA']-201.69)<.06)&(np.abs(a['DEC']+47.48)<.05)&(a['hst_pm_hq_flag']==1)
        return [np.float64(a[k][selected]) for k in ('ID','RA','DEC','pmra','pmdec')]


def predict(catalog,r,w):
    ids,ra,dec,pmx,pmy=catalog
    dt=Time(r['mjd'],format='mjd').jyear-2002.5
    sky=np.stack((ra+(pmx+BULK[0])*dt/(3600000*np.cos(np.deg2rad(dec))),
                  dec+(pmy+BULK[1])*dt/3600000),axis=-1)
    xy=w.all_world2pix(sky,0,quiet=True)
    inside=(xy.min(1)>5)&(xy.max(1)<1008)
    return ids[inside].astype(int),xy[inside],sky[inside]


def prepare(path,output,r):
    with fits.open(path) as hd:
        assert hd[0].header['ROOTNAME'].lower()==r['id']
        assert hd[0].header['PROPOSID']==11928 and hd[0].header['FILTER']=='F160W'
        frame=hd['SCI']
        assert frame.data.shape==(1014,1014) and np.isfinite(frame.data).all()
        w=WCS(frame.header)
        header=w.to_header(relax=True)
        header['DATE-OBS']=hd[0].header['DATE-OBS']+'T'+hd[0].header['TIME-OBS']
        header['OBJECT']='Omega Cen'
        header['FILTER']=hd[0].header['FILTER']
        header['EXPTIME']=hd[0].header['EXPTIME']
        header['BUNIT']=frame.header['BUNIT']
        fits.writeto(output,frame.data,header)
        np.testing.assert_array_equal(fits.getdata(output),frame.data)
        q=WCS(fits.getheader(output))
        grid=np.stack(np.meshgrid(np.linspace(0,1013,13),np.linspace(0,1013,13)),axis=-1).reshape(-1,2)
        assert np.max(np.abs(w.all_pix2world(grid,0)-q.all_pix2world(grid,0)))<1e-10
        return frame.data.astype('f8'),hd['DQ'].data.copy(),w


def centroids(data,dq):
    # External measurement only. The CLI receives all SCI samples unchanged.
    hi=ndimage.maximum_filter(data,size=7)
    clean=ndimage.maximum_filter(dq,size=5)==0
    y,x=np.where((data==hi)&(data>500)&clean)
    ok=(x>=5)&(x<1009)&(y>=5)&(y<1009)
    x,y=x[ok],y[ok]
    u,v=np.meshgrid(np.arange(-4,5),np.arange(-4,5))
    pixels=data[y[:,None,None]+v,x[:,None,None]+u]
    bg=np.median(pixels[:,u*u+v*v>=12],axis=1)
    a=np.maximum(pixels-bg[:,None,None],0)
    ox,oy=np.zeros(len(y)),np.zeros(len(y))
    for _ in range(10):
        kernel=np.exp(-((u-ox[:,None,None])**2+(v-oy[:,None,None])**2)/(2*1.1**2))
        wt=kernel*a
        ox=np.sum(wt*u,axis=(1,2))/wt.sum((1,2))
        oy=np.sum(wt*v,axis=(1,2))/wt.sum((1,2))
    valid=(np.hypot(ox,oy)<1.1)&(bg<data[y,x]*.2)
    return np.stack((x+ox,y+oy),axis=-1)[valid]


def observed(catalog,r,data,dq,w):
    obs=centroids(data,dq)
    ids,xy,sky=predict(catalog,r,w)
    delta,j=cKDTree(xy).query(obs,k=2)
    keep=(delta[:,0]<1.0)&(delta[:,1]>1.20)
    match=j[keep,0]
    assert len(set(ids[match]))==len(match)
    return ids[match],np.column_stack((obs[keep],sky[match]))


def sample(ties):
    # Take one per cell starting near the center, without ranking on error.
    x,y=np.meshgrid(np.arange(8)+.5,np.arange(8)+.5)
    sites=np.column_stack((x.ravel(),y.ravel()))*1014/8
    order=np.argsort(np.linalg.norm(sites-506.5,axis=1),kind='stable')
    used=[]
    for i in order:
        d=np.linalg.norm(ties[:,:2]-sites[i],axis=1)
        d[used]=np.inf
        used.append(int(d.argmin()))
    return np.array(used)


def errors(path,ties):
    w=WCS(fits.getheader(path),naxis=2)
    model=w.all_world2pix(ties[:,2:],0,maxiter=100,tolerance=1e-10)
    return np.linalg.norm(model-ties[:,:2],axis=1)


def regions(points):
    centers=points-506.5
    for i,j in [(-1,-1),(1,-1),(-1,1),(1,1)]:
        yield (centers[:,0]*i>253.5)&(centers[:,1]*j>253.5)
    yield np.abs(centers).max(axis=1)<=253.5


def rms(values):
    return float(np.sqrt(np.mean(values**2)))


def trial(cli,r,folder,data,ids,ties):
    image=folder/'input.fit'
    keep=sample(ties)
    valid=np.delete(ties,keep,axis=0)
    assert len(valid)>=500 and len(set(keep))==64
    sip=folder/'quadratic.fit'
    tan=folder/'linear.fit'
    csv=folder/'ties.csv'
    np.savetxt(csv,ties[keep],delimiter=',',header='x,y,ra,dec',comments='',fmt='%.12f')
    values=np.loadtxt(csv,delimiter=',',skiprows=1)
    train=values[np.arange(len(keep))%4!=3]
    checks=values[3::4]
    assert 4096<csv.stat().st_size<=32768
    subprocess.run([cli,'process',image,tan,'solve='+','.join('%.12f'%x for x in train.ravel())],
                   check=True,timeout=60)
    subprocess.run([cli,'fitsip',image,csv,sip],check=True,timeout=60)
    for result in (tan,sip):
        np.testing.assert_array_equal(fits.getdata(result),data)
    a,b=errors(tan,valid),errors(sip,valid)
    h=fits.getheader(sip)
    assert h["BMSTARS"]==48 and h['A_ORDER']==2 and h['B_ORDER']==2
    assert abs(rms(errors(tan,checks))-h['BMLRMS'])<1e-6
    assert abs(rms(errors(sip,checks))-h['BMVRMS'])<1e-6
    assert np.max(errors(sip,values))<=2 and h['BMVRMS']<=.85*h['BMLRMS']
    masks=list(regions(valid[:,:2]))
    limits=[]
    for mask in masks:
        assert mask.sum()>=40
        limits.append([int(mask.sum()),*map(float,np.percentile([a[mask],b[mask]],95,axis=1))])
    rng=np.random.default_rng(20261228)
    # Spatial bootstrap, resampling populated detector cells, conditional on this fit.
    labels=(valid[:,0]//126.75).astype(int)+8*(valid[:,1]//126.75).astype(int)
    n=np.bincount(labels,minlength=64)
    v=np.bincount(labels,weights=b*b,minlength=64)
    cells=np.flatnonzero(n)
    draws=rng.choice(cells,(1000,len(cells)))
    spread=np.percentile(np.sqrt(v[draws].sum(1)/n[draws].sum(1)),[2.5,97.5])
    print(r['id'],len(valid),'check',round(h['BMVRMS'],6),'linear',round(rms(a),6),
          'quadratic',round(rms(b),6),'interval',spread.round(6),'worst corner p95',
          round(max(x[2] for x in limits[:4]),6))
    report=dict(id=r['id'],split=r['split'],check_linear=h['BMLRMS'],check_quadratic=h['BMVRMS'],
                stars=len(valid),linear=rms(a),quadratic=rms(b),interval=spread.tolist(),
                regions=limits,input_sha256=sha(image),csv_sha256=sha(csv),output_sha256=sha(sip))
    (folder/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    assert rms(b)<=.5 and rms(b)<rms(a) and all(t[2]<=t[1] for t in limits[:4])
    assert not set(ids[keep])&set(np.delete(ids,keep))
    np.savez(folder/'positions.npz',ids=ids,ties=ties,selected=keep)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cli',type=Path)
    p.add_argument('sources',type=Path)
    p.add_argument('work',type=Path)
    p.add_argument('--split',choices=['development','validation'],required=True)
    p.add_argument('--fetch',action='store_true')
    args=p.parse_args()
    cli=args.cli.resolve(strict=True)
    root=args.sources.resolve()
    folder=args.work.resolve()/args.split
    assert sha(MANIFEST)=="423952a29723f19c628acdfecdeb420131533d39dbb75b18f82393d647877b4b"
    rows=json.loads(MANIFEST.read_text())
    root.mkdir(exist_ok=True,parents=True)
    folder.mkdir(parents=True)
    catalog=root/'astrometry.fits'
    verified(catalog,CATALOG_SHA,ASTROMETRY,args.fetch)
    stars=load_catalog(catalog)
    print('CLI SHA-256',sha(cli))
    for r in rows:
        if r['split']!=args.split:
            continue
        path=root/(r['id']+'_flt.fits')
        verified(path,r['sha256'],ROOT+path.name,args.fetch)
        sub=folder/r['id']
        sub.mkdir()
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',FITSFixedWarning)
            data,dq,w=prepare(path,sub/'input.fit',r)
            ids,ties=observed(stars,r,data,dq,w)
            trial(cli,r,sub,data,ids,ties)
        assert sha(path)==r['sha256']
    assert sha(catalog)==CATALOG_SHA


if __name__=='__main__':
    main()
