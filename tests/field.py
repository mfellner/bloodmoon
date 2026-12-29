"""Blind the fit to an external set of observed stars on HST 11928 image pairs."""
import argparse
import csv
import io
import json
from pathlib import Path
import re
import subprocess
import warnings

from astropy.io import fits
from astropy.wcs import FITSFixedWarning
import numpy as np
from scipy.spatial import cKDTree

import omega

PAIR_MANIFEST=omega.MANIFEST.with_name('omega-pairs.json')
LOCK='5ee5166366e0c0a9b1c5a9814979a9abdb5b78ea9570fc4908ae77e973a0b95a'
DEVELOPMENT=[('ibcj01ttq',b) for b in ('ibcj01u9q','ibcj04jdq','ibcj04jtq','ibcj07e0q','ibcj07elq')]
VALIDATION=[
    ('ibcj03k7q','ibcj03kdq'),('ibcj03k7q','ibcj07efq'),('ibcj03k7q','ibcj06z9q'),
    ('ibcj03kdq','ibcj08j0q'),('ibcj01u3q','ibcj06zpq'),('ibcj06zjq','ibcj08j0q'),
]


def read_images(root,folder,development,fetch):
    assert omega.sha(PAIR_MANIFEST)==LOCK
    catalog=root/'astrometry.fits'
    omega.verified(catalog,omega.CATALOG_SHA,omega.ASTROMETRY,fetch)
    stars=omega.load_catalog(catalog)
    manifest=omega.MANIFEST if development else PAIR_MANIFEST
    assert omega.sha(omega.MANIFEST)=='423952a29723f19c628acdfecdeb420131533d39dbb75b18f82393d647877b4b'
    for r in json.loads(manifest.read_text()):
        if development and r['split']!='development':
            continue
        path=root/(r['id']+'_flt.fits')
        omega.verified(path,r['sha256'],omega.ROOT+path.name,fetch)
        sub=folder/r['id']
        sub.mkdir()
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',FITSFixedWarning)
            data,dq,w=omega.prepare(path,sub/'input.fit',r)
            ids,ties=omega.observed(stars,r,data,dq,w)
        np.savez(sub/'positions.npz',ids=ids,ties=ties)
        assert omega.sha(path)==r['sha256']
    assert omega.sha(catalog)==omega.CATALOG_SHA


def table(cli,mode,a,b):
    p=subprocess.run(['/usr/bin/time','-l',cli,'registration',mode,a,b],
                     capture_output=True,text=True,timeout=60)
    if p.returncode:
        raise RuntimeError(p.stderr.splitlines()[0])
    seconds=float(re.search(r'([.0-9]+) real',p.stderr)[1])
    rss=int(re.search(r'(\d+)\s+maximum resident set size',p.stderr)[1])
    return list(csv.DictReader(io.StringIO(p.stdout))),seconds,rss


def design(q):
    x,y=q.T
    return np.column_stack((x*0+1,x,y,x*x,x*y,y*y))


def validation_points(first,second,c,d):
    with np.load(first/'positions.npz') as p,np.load(second/'positions.npz') as q:
        _,i,j=np.intersect1d(p['ids'],q['ids'],return_indices=True)
        a,b=p['ties'][i,:2],q['ties'][j,:2]
    distinct=(cKDTree(c).query(a)[0]>4)&(cKDTree(d).query(b)[0]>4)
    return a[distinct],b[distinct]


def trial(cli,root,a,b,coverage=None,modes=('field','pairs'),seed_exclusions=None):
    first=root/a
    second=root/b
    files=(first/'input.fit',second/'input.fit')
    rows,elapsed,rss=table(cli,modes[0],*files)
    assert all(None not in row.values() and None not in row for row in rows)
    assert len(rows)==2 and rows[0]['status']=='reference' and rows[1]['status']=='matched',rows
    r=rows[1]
    matches,_,_=table(cli,modes[1],*files)
    assert all(row['light']=='2' and row['role'] in ('fit','check') for row in matches)
    assert r['model'] in ('affine','quadratic')
    assert len(matches)==int(r['matched'])>=32
    train=np.array([row['role']=='fit' for row in matches])
    assert np.array_equal(train,np.arange(len(matches))%4!=3)
    assert (~train).sum()==int(r['checks'])
    c,d,e=[np.array([[float(row[k]) for k in cols] for row in matches])
           for cols in [('x','y'),('u','v'),('du','dv')]]
    for pts in (c,d):
        assert np.isfinite(pts).all() and cKDTree(pts).query(pts,k=2)[0][:,1].min()>4
    m=design(c[train]/1014.)
    linear=np.linalg.lstsq(m[:,:3],d[train],rcond=None)[0]
    curve=np.linalg.lstsq(m,d[train],rcond=None)[0]
    coef=np.array([[float(r[k+suffix]) for k in 'uv'] for suffix in ('0','x','y','xx','xy','yy')])
    fit=design(c)@coef
    np.testing.assert_allclose(d-fit,e,atol=1e-8,rtol=0)
    expected=design(c/1014.)@curve if r['model']=='quadratic' else design(c/1014.)[:,:3]@linear
    np.testing.assert_allclose(fit,expected,rtol=0,atol=1e-8)
    for key,err in [('fit_rms_px',e[train]),('check_rms_px',e[~train]),
                    ('linear_check_px',design(c[~train]/1014.)[:,:3]@linear-d[~train])]:
        np.testing.assert_allclose(float(r[key]),omega.rms(np.linalg.norm(err,axis=1)),rtol=0,atol=1e-8)
    assert np.linalg.norm(e,axis=1).max()<=1.5
    p,q=validation_points(first,second,c,d)
    if seed_exclusions is not None:
        # Keep the original four-pixel rejection and additionally mask all
        # possible initial pattern centers, allowing 1.1 px for recentering.
        ap,bp=seed_exclusions(first),seed_exclusions(second)
        good=(cKDTree(ap).query(p)[0]>5.2)&(cKDTree(bp).query(q)[0]>5.2)
        p,q=p[good],q[good]
    before=np.linalg.norm(design(p/1014.)[:,:3]@linear-q,axis=1)
    after=np.linalg.norm(design(p)@coef-q,axis=1)
    corners=[]
    for mask in omega.regions(p):
        if not mask.any():
            corners.append((0,None,None))
            continue
        corners.append((int(mask.sum()),*[float(np.percentile(v[mask],95)) for v in [before,after]]))
    rng=np.random.default_rng(42)
    idx=rng.integers(len(after),size=(2000,len(after)))
    ci=np.percentile(np.sqrt((after[idx]**2).mean(axis=1)),[2.5,97.5])
    if coverage is not None:
        coverage+=[n for n,_,_ in corners[:4]]
    display=[(n,round(x,6),round(y,6)) if n else (0,None,None) for n,x,y in corners]
    print(a,b,r['model'],len(c),len(p),'RMS',round(omega.rms(before),6),round(omega.rms(after),6),
          '95%',np.round(ci,6),'s',elapsed,'RSS',rss,'regions',display,flush=True)
    return (len(p)>=250 and omega.rms(after)<=.5 and omega.rms(after)<omega.rms(before)
            and any(n for n,_,_ in corners[:4])
            and all(n==0 or y<=x for n,x,y in corners[:4]) and corners[4][0]>0)


def controls(cli,root,folder):
    first=root/'ibcj01ttq/input.fit'
    f,h=fits.getdata(first,header=True)
    for name,pixels in [('blank',np.zeros_like(f)),('wrong',np.roll(f,97,axis=0)),
                        ('sparse',np.where(np.indices(f.shape)[1]<100,f,0))]:
        path=folder/(name+'.fit')
        fits.writeto(path,pixels,h)
        rows,_,_=table(cli,'field',first,path)
        assert rows[1]['status']=='unmatched' and None not in rows[1] and None not in rows[1].values(),name
        pairs,_,_=table(cli,'pairs',first,path)
        assert pairs[0]['role']=='unmatched' and None not in pairs[0] and None not in pairs[0].values()
    # Bright unrelated sky with thousands of distinct peaks and a stale guide.
    other=fits.getdata(root/'ibcj07elq/input.fit')
    fits.writeto(folder/'stale.fit',other,h)
    rows,_,_=table(cli,'field',first,folder/'stale.fit')
    assert rows[1]['status']=='unmatched'
    path=folder/'nowcs.fit'
    fits.writeto(path,f)
    assert subprocess.run([cli,'registration','field',first,path],capture_output=True,timeout=60).returncode


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('sources',type=Path)
    arg.add_argument('work',type=Path)
    arg.add_argument('--split',choices=['development','validation'],required=True)
    arg.add_argument('--fetch',action='store_true')
    args=arg.parse_args()
    cli=args.cli.resolve(strict=True)
    folder=args.work.resolve()/args.split
    folder.mkdir(parents=True)
    development=args.split=='development'
    print('CLI SHA-256',omega.sha(cli),'harness',omega.sha(__file__))
    read_images(args.sources,folder,development,args.fetch)
    if development:
        controls(cli,folder,folder)
    pairs=DEVELOPMENT if development else VALIDATION
    coverage=np.zeros(4,dtype=int)
    results=[trial(cli,folder,*pair,coverage) for pair in pairs]
    print('Independent corner totals',coverage)
    assert (coverage>0).all()
    assert all(results),results


if __name__=='__main__':
    main()
