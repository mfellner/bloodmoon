"""Audit joint maps on development WFC3/IR data using external star positions."""
import argparse
from pathlib import Path
import warnings

from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS
import numpy as np
from scipy.spatial import cKDTree

import field
import joint_sequence as js
import omega
import star_field
import tucanae


def candidates(root,keys):
    for k in keys:
        folder=root/k
        with np.load(folder/'positions.npz') as data:
            yield folder,WCS(fits.getheader(folder/'solved.fit')),data['ids'],data['ties'][:,:2]


def tuc_positions(cache,folders,witness):
    anchors,control=tucanae.extract(cache,witness)
    sky=control.all_pix2world(anchors,0)
    for folder in folders:
        points,w=tucanae.extract(cache,folder.name)
        p=w.all_world2pix(sky,0,tolerance=1e-10,maxiter=100)
        ids,xy=tucanae.associate(points,p)
        np.testing.assert_array_equal(fits.getdata(folder/'input.fit'),
                                      fits.getdata(cache/(folder.name+'_flt.fits'),'SCI'))
        yield folder,w,ids,xy


def exclude(detectors,links):
    # Project every measured reference source through independently
    # supplied WCS into every contributing detector (including a bridge).
    # Mask all potential pattern seeds as well as the actual fit/check ties.
    _,w,refids,ref=detectors[0]
    sky=w.all_pix2world(ref,0)
    use=np.ones(len(ref),bool)
    for i,(folder,control,ids,obs) in enumerate(detectors,1):
        a,b,c=np.intersect1d(refids,ids,return_indices=True)
        assert len(a)==len(set(a)) and len(set(ids))==len(ids)
        xy=control.all_world2pix(sky,0,tolerance=1e-10,maxiter=100)
        assert np.isfinite(xy).all()
        peaks=star_field.seed_exclusions(folder)
        hits=np.array([[float(r[k]) for k in cols] for r in links
                       for index,cols in [('first','xy'),('second','uv')] if int(r[index])==i])
        for stars,radius in [(peaks,5.2),(hits,4.)]:
            tree=cKDTree(stars)
            use&=tree.query(xy)[0]>radius
            use[b]&=tree.query(obs[c])[0]>radius
    return use


def assess(cli,detectors,coverage=None):
    images=[r[0]/'input.fit' for r in detectors]
    assert all(not WCS(fits.getheader(p)).has_celestial for p in images)
    summary,edges=js.evaluate(cli,images,(1014,1014))
    links=js.report(cli,'joint-pairs',images)
    linear=js.dense_solution(links,len(images),3,1014,1014)
    use=exclude(detectors,links)
    first,_,refids,ref=detectors[0]
    print(first.name,len(images),'lights',len(edges),'edges',len(links),'ties',
          len(set(r['track'] for r in links)),'tracks',int(use.sum()),'reference checks')
    result=[]
    for i,((folder,_,ids,obs),row) in enumerate(zip(detectors[1:],summary[1:],strict=True)):
        _,p,q=np.intersect1d(refids,ids,return_indices=True)
        a,b=ref[p][use[p]],obs[q][use[p]]
        assert len(a)
        z=js.design(a)@js.coeff(row)
        before=np.linalg.norm(field.design(a/1014.)[:,:3]@linear[i][0]-b,axis=1)
        after=np.linalg.norm(z-b,axis=1)
        # Compare with an independent pair-only fit when there is a direct edge.
        direct=[r for r in links if int(r['first'])==1 and int(r['second'])==i+2 and r['role']=='fit']
        baselines=[before]
        if direct:
            x,y=[np.array([[float(r[k]) for k in names] for r in direct]) for names in ('xy','uv')]
            local=np.linalg.lstsq(field.design(x)[:,:3],y,rcond=None)[0]
            baselines.append(np.linalg.norm(field.design(a)[:,:3]@local-b,axis=1))
        ok=len(a)>=250 and omega.rms(after)<=.5 and all(omega.rms(after)<omega.rms(e) for e in baselines)
        masks=list(omega.regions(a))
        ok&=any(m.any() for m in masks[:4]) and masks[-1].any()
        corners=[]
        for quadrant,m in enumerate(masks[:4]):
            if m.any():
                if coverage is not None:coverage.add(quadrant)
                delta=np.percentile(after[m],95)-min(np.percentile(e[m],95) for e in baselines)
                corners.append((int(m.sum()),round(float(delta),6)))
                ok&=delta<=0
            else:
                corners.append((0,None))
        rng=np.random.default_rng(42)
        samples=rng.choice(after,(2000,len(a)),replace=True)
        interval=np.percentile(np.sqrt(np.mean(samples**2,axis=1)),[2.5,97.5])
        print(folder.name,row['model'],len(a),'RMS',*[round(omega.rms(e),6) for e in baselines+[after]],
              '95%',np.round(interval,6),'center',int(masks[-1].sum()),'corner deltas',corners,
              'PASS' if ok else 'FAIL',flush=True)
        result.append(bool(ok))
    return result


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for name in ('cli','omega','tucanae','cache'):
        arg.add_argument(name,type=Path)
    a=arg.parse_args()
    cli=a.cli.resolve(strict=True)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',FITSFixedWarning)
        keys=[field.DEVELOPMENT[0][0]]+[p[1] for p in field.DEVELOPMENT]
        omega_frames=list(candidates(a.omega,keys))
        groups=tucanae.manifest('development')[1]
        paths=[a.tucanae/'1'/groups[0][0]]+[a.tucanae/str(i)/r[1] for i,r in enumerate(groups,1)]
        tuc_frames=list(tuc_positions(a.cache,paths,groups[0][2]))
        scores=[]
        for frames in [omega_frames,tuc_frames]:
            scores.extend(assess(cli,frames))
        for frames in [omega_frames,tuc_frames]:
            images=[r[0]/'input.fit' for r in frames]
            js.evaluate(cli,[images[0],*images[:0:-1]],(1014,1014))
        js.evaluate(cli,[omega_frames[i][0]/'input.fit' for i in [0,1,4]],(1014,1014))
        for group,other in [(omega_frames,tuc_frames),(tuc_frames,omega_frames)]:
            paths=[r[0]/'input.fit' for r in group[:2]+other[:2]]
            for mode in ('joint-field','joint-pairs'):
                assert 'Light 3' in js.report(cli,mode,paths,False)
        print('Reversed inputs, three-exposure inverse and two disconnected fields passed')
        print('External gates',sum(scores),'of',len(scores))
        assert all(scores)


if __name__=='__main__':
    main()
