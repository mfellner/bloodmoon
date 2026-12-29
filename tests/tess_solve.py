"""Evaluate the blind CLI on stripped detectors and disjoint external stars."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import time
import warnings

from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np
from scipy.spatial import cKDTree

from omega import sha
from tess import inventory,science,options

CHECK='897e7d27b08a1bdc6cadd8bf7b1443796ec6defe7f4ea85763e98a79ab0a752e'


def grid(n):
    xy=np.linspace(0,2047,n)
    return np.array([[x,y] for x in xy for y in xy])


def projection(h):
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore',category=FITSFixedWarning,message="'datfix' made the change.*")
        return WCS(h)


def dot(sky,center):
    a,d=np.deg2rad(sky.T)
    x,y=np.deg2rad(center)
    return np.cos(a-x)*np.cos(d)*np.cos(y)+np.sin(d)*np.sin(y)


def footprint_cone(w,c):
    # A SIP polynomial can diverge outside the detector. Enclose its
    # actual footprint before asking WCSLIB for the inverse map. The
    # norm of the inverse gnomonic derivative is at most one.
    assert list(w.wcs.ctype)==['RA---TAN-SIP','DEC--TAN-SIP']
    r=np.abs(np.array([[45.,1.],[2092.,2048.]])-w.sip.crpix).max(axis=0)
    jac=np.eye(2)
    for k,p in enumerate((w.sip.a,w.sip.b)):
        for i,j in np.ndindex(p.shape):
            if i:jac[k,0]+=i*abs(p[i,j])*r[0]**(i-1)*r[1]**j
            if j:jac[k,1]+=j*abs(p[i,j])*r[0]**i*r[1]**(j-1)
    # Every detector position lies within half a grid diagonal.
    lip=np.linalg.norm(w.pixel_scale_matrix,ord=2)*np.linalg.norm(jac,ord=2)
    sampled=w.all_pix2world(grid(33)+[44,0],0)
    angle=np.rad2deg(np.arccos(np.clip(dot(sampled,c),-1,1))).max()
    bound=angle+lip*np.sqrt(2)*2047/64+1e-8
    assert 0<bound<15
    return np.cos(np.deg2rad(bound)),np.linalg.norm(jac,ord=2)


def inside(w,sky):
    c=w.all_pix2world([[1067.5,1023.5]],0)[0]
    cone,slope=footprint_cone(w,c)
    near=np.flatnonzero(dot(sky,c)>cone)
    if not len(near):return near,np.empty((0,2))
    # Also bound the position on the undistorted focal plane. This
    # excludes sources outside the camera where SIP cannot be inverted.
    mesh=grid(129)+[44,0]
    tree=cKDTree(w.sip_pix2foc(mesh,0)+w.wcs.crpix)
    distance,_=tree.query(w.wcs_world2pix(sky[near],0))
    near=near[distance<=slope*np.sqrt(2)*2047/256+1e-6]
    if not len(near):return near,np.empty((0,2))
    loc=w.all_world2pix(sky[near],0,quiet=False,maxiter=100,tolerance=1e-8)-[44,0]
    # The acceptance tests below include the detector edges and corners.
    active=np.all((loc>=0)&(loc<=2047),axis=1)
    ids=near[active]
    pix=loc[active]
    back=w.all_pix2world(pix+[44,0],0)
    assert np.all(dot(back,sky[ids].T)>1-1e-11)
    return ids,pix


def differences(known,answer,pix):
    truth=known.all_pix2world(pix+[44,0],0)
    xy=answer.all_world2pix(truth,0,tolerance=1e-8,maxiter=60)
    d=np.linalg.norm(xy-pix,axis=1)
    assert np.isfinite(d).all()
    return dict(count=len(d),rms=float(np.sqrt((d*d).mean())),median=float(np.median(d)),
                p95=float(np.percentile(d,95)),maximum=float(d.max()))


def evaluate(known,answer,witness):
    test=grid(33)
    same=np.linalg.det(known.pixel_scale_matrix)*np.linalg.det(answer.pixel_scale_matrix)>0
    stats=dict(parity=bool(same),witness=differences(known,answer,witness),
               grid=differences(known,answer,test))
    c=test/2047.-.5
    stats['center']=differences(known,answer,test[(np.abs(c)<=.25).all(1)])
    stats['corners']=[]
    for dx,dy in [(-1,-1),(1,-1),(-1,1),(1,1)]:
        pick=(c[:,0]*dx>=.25)&(c[:,1]*dy>=.25)
        stats['corners'].append(differences(known,answer,test[pick]))
    stats['pass']=bool(same and stats['witness']['rms']<=.5 and stats['grid']['rms']<=.5)
    return stats


def solve(cli,db,src,dest):
    cmd=['/usr/bin/time','-lp',cli,'blind',src,db,dest]
    start=time.monotonic()
    run=subprocess.run(cmd,cwd=dest.parent,timeout=90,capture_output=True,text=True)
    wall=time.monotonic()-start
    dest.with_suffix('.log').write_text(run.stdout+run.stderr)
    peak=int(re.search(r'(\d+)\s+maximum resident',run.stderr)[1])
    row=dict(file=src.name,wall_s=round(wall,4),rss=peak,exit=run.returncode)
    if run.returncode:
        assert run.returncode==1 and not dest.exists()
        return row
    n,m,k,u,v=run.stdout.strip().splitlines()[-1].split(',')
    row.update(fit=int(n),checks=int(m),order=int(k),rms=float(u),check_rms=float(v),sha256=sha(dest))
    assert row['fit']>=16 and row['checks']>=8 and row['rms']<=.5 and row['check_rms']<=.5
    return row


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for name in ('cli','db','catalog','raw','images','output'):arg.add_argument(name,type=Path)
    options(arg)
    a=arg.parse_args()
    cli,db,cat,raw,images,out=[p.resolve() for p in (a.cli,a.db,a.catalog,a.raw,a.images,a.output)]
    out.mkdir()
    assert sha(cat)==CHECK
    assert sha(db)=='626153d109bac8d0d9630f061291b6715e83a04ad838126ad3156ecfdb47a796'
    table=np.loadtxt(cat,delimiter=',',skiprows=1)
    assert len(table)==23591 and np.all(table[:,0]%5==0)
    plan=json.loads((images/'receipts.json').read_text())
    unavailable=[]
    assert plan==list(inventory(raw,a.reserved,False,a.spaced,unavailable=unavailable))
    selected=[r for r in plan if not r['quality']]
    inputs=json.loads((images/'stripped.json').read_text())
    assert len(inputs)==len(selected)==(20 if a.spaced else 24 if a.reserved else 16)-len(unavailable)
    report=dict(cli=sha(cli),index=sha(db),reserved=a.reserved,spaced=a.spaced,fields=[],overlaps=[],shared_stars=0)
    report['unavailable']=unavailable
    seen=set()
    footprints=[]
    for receipt,entry in zip(selected,inputs,strict=True):
        src=images/entry['file']
        assert src.parent==images and not src.is_symlink() and sha(src)==entry['sha256']
        data,h=fits.getdata(src,header=True)
        assert set(h).issubset({'SIMPLE','BITPIX','NAXIS','NAXIS1','NAXIS2','EXTEND'})
        with fits.open(raw/receipt['name']) as f:
            w=projection(f[1].header)
            pixels=f[1].data[science(f[1].header)]
            active=np.isfinite(pixels)
            assert np.count_nonzero(~active)==entry['masked']
            np.testing.assert_array_equal(pixels[active],data[active])
        ids,pix=inside(w,table[:,1:3])
        assert len(ids)>=8
        report['shared_stars']+=len(set(ids)&seen)
        seen.update(ids)
        border=grid(65)
        edge=border[((border==0)|(border==2047)).any(1)]
        corners=w.all_pix2world(edge+[44,0],0)
        for j,(previous,world) in enumerate(footprints):
            hits=[len(inside(previous,corners)[0]),len(inside(w,world)[0])]
            if any(hits):report['overlaps'].append([j+1,len(footprints)+1,*hits])
        footprints.append((w,corners))
        target=out/src.name
        row=solve(cli,db,src,target)
        row.update(archive=receipt['name'],witnesses=len(ids))
        report['fields'].append(row)
        assert sha(src)==entry['sha256'] and sha(raw/receipt['name'])==receipt['sha256']
        if row['exit']:
            print(src.name,'UNSOLVED',row['wall_s'],flush=True)
            continue
        result,head=fits.getdata(target,header=True)
        np.testing.assert_array_equal(data,result)
        assert head['BMCHECK']==row['checks'] and head['BMSTARS']==row['fit']
        assert head['BMRMS']>=0 and abs(head['BMVRMS']-row['check_rms'])<=1e-10
        q=evaluate(w,projection(head),pix)
        row.update(q)
        worst=max(c['rms'] for c in q['corners'])
        print(src.name,row['fit'],row['checks'],row['order'],len(pix),
              'RMS witness grid worst-corner max %.5f %.5f %.5f %.5f'%(
                  q['witness']['rms'],q['grid']['rms'],worst,q['grid']['maximum']),
              's',row['wall_s'],'rss',row['rss'],'PASS' if q['pass'] else 'FAIL',flush=True)
    assert sha(cli)==report['cli'] and sha(db)==report['index'] and sha(cat)==CHECK
    with (out/'results.json').open('x') as file:
        json.dump(report,file,indent=2,allow_nan=False)
        file.write('\n')
    ok=sum(r.get('pass',False) for r in report['fields'])
    bad=sum(not r['exit'] and not r['pass'] for r in report['fields'])
    print('Accepted',ok,'false or inaccurate',bad,'unidentified',len(inputs)-ok-bad)
    print('Overlapping fields',report['overlaps'],'shared stars',report['shared_stars'])
    assert not unavailable,('No eligible cadence',unavailable)
    assert not bad and ok>=(19 if a.spaced else 23 if a.reserved else 16)
    assert not report['overlaps'] and not report['shared_stars']


if __name__=='__main__':main()
