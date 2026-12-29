"""Cross-filter checks of HST 11677. See tracking/tucanae.md."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import traceback
import warnings

from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

import field
import field_siril
import field_stack
import omega
import star_field

BASE=Path(__file__).resolve().parents[1]/'tracking'
LOCK='f374b033975dc1f6433c0a11179ed88f18b0e32de7c0eedfe76d8507903a5c33'


def manifest(split):
    path=BASE/'tucanae.json'
    assert omega.sha(path)==LOCK
    plan=json.loads(path.read_text())
    rows=[r for r in plan['products'] if r['split']==split]
    assert set(r['id'] for r in rows)==set(i for p in plan['pairs'][split] for i in p)
    return rows,plan['pairs'][split]


def verify(p,r):
    checks=0
    with fits.open(p,memmap=False) as hd:
        hd.verify('exception')
        h=hd[0].header
        assert h['ROOTNAME'].lower()==r['id'] and h['PROPOSID']==r.get('proposal',11677)
        assert h['INSTRUME']=='WFC3' and h['DETECTOR']=='IR' and h['FILTER']==r['band']
        assert abs(h['EXPTIME']-r['seconds'])<1.1 and abs(h['EXPSTART']-r['mjd'])<.0001
        for ext in hd:
            if 'CHECKSUM' in ext.header:
                assert ext.verify_checksum()==1
                checks+=1
            if 'DATASUM' in ext.header:
                assert ext.verify_datasum()==1
                checks+=1
        for name in ('SCI','DQ','ERR'):
            assert hd[name].data.shape==(1014,1014) and np.isfinite(hd[name].data).all()
    return checks


def download(cache,split,fetch):
    rows,_=manifest(split)
    return fetch_products(cache,rows,fetch,BASE/'tucanae-sha256.json')


def fetch_products(cache,rows,fetch,known):
    cache.mkdir(parents=True,exist_ok=True)
    hashes=json.loads(known.read_text()) if known.is_file() else {}
    receipts={}
    for r in rows:
        key=r['id']
        prefix={11677:'ib6v',11931:'ibbw',11453:'iabf'}[r.get('proposal',11677)]
        assert len(key)==9 and key.isascii() and key.isalnum() and key.startswith(prefix)
        p=cache/(key+'_flt.fits')
        if fetch and not p.exists():
            if shutil.disk_usage(cache).free<9*1024**3:
                raise RuntimeError('Insufficient free space')
            with tempfile.TemporaryDirectory(dir=cache) as tmp:
                part=Path(tmp)/p.name
                with part.open('xb') as f:
                    q=subprocess.run(['curl','--fail','--silent','--location','--proto','=https',
                                      '--proto-redir','=https','--max-time','1200',omega.ROOT+p.name],
                                     stdout=f)
                if q.returncode:
                    raise RuntimeError((p.name,q.returncode))
                verify(part,r)
                if key in hashes:
                    assert omega.sha(part)==hashes[key],key
                part.chmod(0o400)
                p.hardlink_to(part)
        assert not p.is_symlink() and p.is_file()
        checks=verify(p,r)
        receipts[key]=omega.sha(p)
        if key in hashes:
            assert receipts[key]==hashes[key],key
        print(key,r['band'],checks,'checks',receipts[key],flush=True)
    return receipts


def detect(data,dq,err):
    # Independent witness positions. These masks do not change the CLI data.
    mid=np.median(data)
    threshold=mid+10*1.4826*np.median(np.abs(data-mid))
    active=(data>threshold)&(ndimage.maximum_filter(dq,size=5)==0)&(err>0)
    # Strictly brighter than all neighbors in the 7 x 7 window.
    neighbors=np.ones((7,7),dtype=bool)
    neighbors[3,3]=False
    y,x=np.where(active&(data>ndimage.maximum_filter(data,footprint=neighbors)))
    keep=(x>=5)&(x<1009)&(y>=5)&(y<1009)
    x,y=x[keep],y[keep]
    u,v=np.meshgrid(np.arange(-4,5),np.arange(-4,5))
    patch=data[y[:,None,None]+v,x[:,None,None]+u]
    bg=np.median(patch[:,u*u+v*v>=12],axis=1)
    good=data[y,x]-bg>=10*err[y,x]
    x,y=x[good],y[good]
    a=np.maximum(patch[good]-bg[good,None,None],0)
    ox,oy=np.zeros(len(y)),np.zeros(len(y))
    for _ in range(10):
        radius=(u-ox[:,None,None])**2+(v-oy[:,None,None])**2
        wt=a*np.exp(-radius/(2*1.1**2))
        ox=(wt*u).sum((1,2))/wt.sum((1,2))
        oy=(wt*v).sum((1,2))/wt.sum((1,2))
    valid=np.hypot(ox,oy)<1.1
    return np.column_stack((x+ox,y+oy))[valid]


def extract(cache,key,target=None):
    with fits.open(cache/(key+'_flt.fits'),memmap=False) as hd:
        raw=hd['SCI'].data
        w=WCS(hd['SCI'].header)
        assert w.has_celestial
        if target:
            target.mkdir()
            control=target/'solved.fit'
            image=target/'input.fit'
            fits.writeto(control,raw,w.to_header(relax=True))
            fits.writeto(image,raw)
            for path in (control,image):
                np.testing.assert_array_equal(raw,fits.getdata(path))
                path.chmod(0o400)
            assert not WCS(fits.getheader(image)).has_celestial
            grid=np.stack(np.meshgrid(np.linspace(0,1013,13),np.linspace(0,1013,13)),axis=-1).reshape(-1,2)
            copy=WCS(fits.getheader(control))
            np.testing.assert_allclose(w.all_pix2world(grid,0),copy.all_pix2world(grid,0),rtol=0,atol=1e-10)
        points=detect(raw.astype(float),hd['DQ'].data,hd['ERR'].data.astype(float))
        return points,w


def associate(observed,predicted):
    if min(len(observed),len(predicted))<2:
        return np.empty(0,dtype=int),np.empty((0,2))
    d,idx=cKDTree(predicted).query(observed,k=2)
    back,which=cKDTree(observed).query(predicted,k=2)
    ids=idx[:,0]
    allowed=(d[:,0]<1)&(d[:,1]>1.2)&(back[ids,1]>1.2)
    allowed&=which[ids,0]==np.arange(len(ids))
    assert len(set(ids[allowed]))==allowed.sum()
    return ids[allowed],observed[allowed]


def prepare(cache,triple,folder):
    a,b,anchor=triple
    folder.mkdir()
    witness,ref=extract(cache,anchor)
    sky=ref.all_pix2world(witness,0)
    sets=[]
    print('Witness',anchor,len(sky),flush=True)
    for k in (a,b):
        obs,w=extract(cache,k,folder/k)
        projected=w.all_world2pix(sky,0,tolerance=1e-10,maxiter=100)
        ids,xy=associate(obs,projected)
        sets.append(set(ids))
        np.savez(folder/k/'positions.npz',ids=ids,ties=xy)
        print(k,'detected',len(obs),'identified',len(ids),flush=True)
    print('Shared before exclusions',len(sets[0]&sets[1]),flush=True)


def control():
    # A missing opposite match and a second close peak on either side
    # must each preclude an unambiguous external identification.
    measured=np.array([[0,0],[4,4],[4.5,4.5],[8,8],[12,12],[26,26]],float)
    predicted=np.array([[0,.1],[4,4],[8,8],[8,8.5],[12,13],[25.5,26]],float)
    ids,xy=associate(measured,predicted)
    np.testing.assert_array_equal(ids,[0,5])
    np.testing.assert_array_equal(xy,measured[[0,5]])


def inputs(cache,work,split):
    _,pairs=manifest(split)
    work.mkdir()
    control()
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',FITSFixedWarning)
        for i,triple in enumerate(pairs,1):
            prepare(cache,triple,work/str(i))


def disjoint(cli,work):
    # The first visit is well away from every field on the southern strip.
    pairs=manifest('validation')[1]
    first,second=(work/str(i+1)/pairs[i][0]/'input.fit' for i in [0,1])
    for a,b in [(first,second),(second,first)]:
        out=work/'disjoint.fit'
        assert field.table(cli,'star-field',a,b)[0][1]['status']=='unmatched'
        assert field.table(cli,'star-pairs',a,b)[0][0]['role']=='unmatched'
        field_stack.run(cli,'stack','mean',out,'--star-field',a,b,ok=False)
        assert not out.exists()
    print('Non-overlap rejected in both orders',flush=True)


def paired_runs(cli,siril,folder,a,b,number,count,matched):
    images=[folder/k/'input.fit' for k in (a,b)]
    trials=[]
    for i in range(count):
        result=field_siril.one(cli,siril,images,folder/str(i),bool((i+number)%2),'stars')
        (folder/f'{i}.json').write_text(json.dumps(result,indent=2))
        trials.append(result)
    for app in ('blood','siril'):
        stats=[row[app] for row in trials]
        assert len({r.get('pixels') for r in stats})==1
        times=[r['seconds'] for r in stats]
        print(app,'completed',sum(v['success'] for v in stats),
              'wall',[min(times),float(np.median(times)),max(times)],
              'peak',max(r['bytes'] for r in stats),'stored',max(r['retained_bytes'] for r in stats),flush=True)
    assert all(t['blood']['success']==matched for t in trials)
    return trials[0]['siril']['success']


def assess(cli,siril,cache,work,split):
    _,pairs=manifest(split)
    cli=cli.resolve(strict=True)
    siril=siril.resolve(strict=True)
    work=work.resolve()
    print('CLI',omega.sha(cli),'Siril',omega.sha(siril),'test',omega.sha(__file__),flush=True)
    coverage=np.zeros(4,dtype=int)
    failures=[]
    if split=='validation':
        disjoint(cli,work)
    for j,(a,b,anchor) in enumerate(pairs):
        target=work/str(j+1)
        files=[target/k/'input.fit' for k in (a,b)]
        print('Pair',j+1,a,b,'anchor',anchor,flush=True)
        for k,path in zip((a,b),files):
            np.testing.assert_array_equal(fits.getdata(cache/(k+'_flt.fits'),'SCI'),fits.getdata(path))
        rows,_,_=field.table(cli,'star-field',*files)
        assert rows[0]['status']=='reference' and rows[1]['status'] in ('matched','unmatched')
        matched=rows[1]['status']=='matched'
        available=paired_runs(cli,siril,target,a,b,j,5 if split=='validation' else 1,matched)
        if not available:
            failures.append((j+1,'Siril registration'))
        if not matched:
            failures.append((j+1,'Blood Moon registration'))
            continue
        model=field.trial(cli,target,a,b,coverage,modes=('star-field','star-pairs'),
                          seed_exclusions=star_field.seed_exclusions)
        # A floating-point difference between two equivalent affine
        # evaluations must never satisfy strict improvement.
        if not model or rows[1]['model']=='affine':
            failures.append((j+1,'geometry'))
        # A failed threshold must not hide a different pair. Preserve the
        # complete assertion for independent reproduction of each failure.
        for name in ('mean','external'):
            try:
                if name=='mean':
                    if not field_stack.stack(cli,target,target,a,b,False,stars=True):
                        failures.append((j+1,'affine or flux'))
                else:
                    with warnings.catch_warnings():
                        warnings.simplefilter('ignore',FITSFixedWarning)
                        data=field_siril.evaluate(cli,target,a,b,target/'0',available,stars=True)
                    (target/'statistics.json').write_text(json.dumps(data,indent=2))
                    print(data,flush=True)
                    for key,row in data.items():
                        failures.extend((j+1,key,check) for check,v in row['checks'].items() if not v)
            except AssertionError:
                traceback.print_exc()
                failures.append((j+1,name+' assertion'))
    print('Corner totals',coverage,'failures',failures,flush=True)
    return (coverage>0).all() and not failures


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cache',type=Path)
    arg.add_argument('--split',choices=['development','validation'],required=True)
    arg.add_argument('--fetch',action='store_true')
    arg.add_argument('--prepare',type=Path)
    arg.add_argument('--compare',nargs=2,type=Path,metavar=('CLI','SIRIL'))
    args=arg.parse_args()
    if args.compare and not args.prepare:
        arg.error('Pass a new --prepare directory for comparisons')
    prior=download(args.cache,args.split,args.fetch)
    if args.prepare:
        try:
            inputs(args.cache,args.prepare,args.split)
            if args.compare:
                assert assess(*args.compare,args.cache,args.prepare,args.split)
        finally:
            assert prior=={k:omega.sha(args.cache/(k+'_flt.fits')) for k in prior}
