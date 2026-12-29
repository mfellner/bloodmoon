"""Cross-check a WCS-free multi-visit joint stack using an independent passband."""
import argparse
import json
from pathlib import Path
import statistics
import warnings

from astropy.io import fits
from astropy.wcs import FITSFixedWarning
import numpy as np
from scipy import ndimage

import field_siril
import field_stack
import joint_fields
import joint_sequence as js
import joint_stack
import omega
import tucanae

LOCK='eb54062aca91ae164fbf02e34bb1bdf6fc71effd97a56fa18d38ccb40e6cb08d'


def products(split):
    if split=='development':
        rows,pairs=tucanae.manifest(split)
        ids=[pairs[0][0]]+[item[1] for item in pairs]+[pairs[0][2]]
        return [next(r for r in rows if r['id']==name) for name in ids]
    if split=='rotated':
        path=tucanae.BASE/'joint-rotated.json'
        assert omega.sha(path)=='77b9393a4168be43b445829d24e8d0c6c31e526a77eb8e053e8c5f21790d311c'
        rows=json.loads(path.read_text())
        prior={r['id'] for s in ('development','validation') for r in tucanae.manifest(s)[0]}
        prior.update(r['id'] for r in products('validation'))
        assert len(rows)==len(set(r['id'] for r in rows))==7
        assert prior.isdisjoint(r['id'] for r in rows)
        assert [r['proposal'] for r in rows]==[11931]*6+[11453]
        assert [r['band'] for r in rows]==['F160W']*6+['F110W']
        assert np.all(np.diff([r['mjd'] for r in rows[:-1]])>0)
        return rows
    path=tucanae.BASE/'joint-holdout.json'
    assert omega.sha(path)==LOCK
    rows=json.loads(path.read_text())
    old={r['id'][4:6] for role in ('development','validation') for r in tucanae.manifest(role)[0]}
    assert not old.intersection(r['id'][4:6] for r in rows)
    assert len(rows)==len(set(r['id'] for r in rows))==7
    assert [r['band'] for r in rows]==['F160W']*6+['F110W']
    assert np.all(np.diff([r['mjd'] for r in rows[:-1]])>0)
    return rows


def extract(cache,rows,folder):
    folder.mkdir()
    dirs=[]
    for r in rows[:-1]:
        path=folder/r['id']
        tucanae.extract(cache,r['id'],path)
        dirs.append(path)
    return list(joint_fields.tuc_positions(cache,dirs,rows[-1]['id']))


def sky_reference(dets):
    # WCSLIB + interpolating cubic spline with nearest boundary extension.
    # Treat uncovered pixels as missing contributions, never dark signal.
    (_,w,_,_),*others=dets
    total=fits.getdata(dets[0][0]/'input.fit').astype(float)
    count=np.ones_like(total)
    for folder,other,_,_ in others:
        source=fits.getdata(folder/'input.fit').astype(float)
        for start in range(0,len(source),128):
            strip=total[start:start+128]
            ns=count[start:start+128]
            y,x=np.indices(strip.shape)
            sky=w.all_pix2world(x,y+start,0)
            u,v=other.all_world2pix(*sky,0,tolerance=1e-10,maxiter=100)
            assert np.isfinite(u).all() and np.isfinite(v).all()
            valid=(u>=0)&(u<=1013)&(v>=0)&(v<=1013)
            strip[valid]+=ndimage.map_coordinates(source,[v[valid],u[valid]],order=3,mode='nearest')
            ns[valid]+=1
    return total/count


def linear_stack(paths,ties):
    models=js.dense_solution(ties,len(paths),3,1014,1014)
    rows=[{}]
    for coef,_,_ in models:
        scaled=coef/np.array([[1.],[1014.],[1014.]])
        row={key+term:scaled[i,j] if i<3 else 0. for i,term in enumerate(
            ('0','x','y','xx','xy','yy','xxx','xxy','xyy','yyy')) for j,key in enumerate('uv')}
        rows.append(row)
    return joint_stack.expected(paths,rows)[0]


def common(dets,ties):
    ids=dets[0][2][joint_fields.exclude(dets,ties)]
    for _,_,keys,xy in dets:
        ok=(xy.min(axis=1)>16)&(xy.max(axis=1)<997)
        ids=np.intersect1d(ids,keys[ok])
    assert len(ids)>0,'No common external controls'
    positions=[]
    for _,_,keys,xy in dets:
        found,_,at=np.intersect1d(ids,keys,return_indices=True)
        np.testing.assert_array_equal(found,ids)
        positions.append(xy[at])
    flux=np.stack([field_stack.stars(fits.getdata(d[0]/'input.fit'),p)[0]
                   for d,p in zip(dets,positions,strict=True)])
    valid=(flux>0).all(axis=0)
    print('Common',len(ids),'positive in every light',valid.sum(),flush=True)
    return positions[0][valid],flux[:,valid].mean(axis=0)


def paired(cli,siril,images,root,n):
    trials=[]
    for i in range(n):
        folder=root/str(i+1)
        result=field_siril.one(cli,siril,images,folder,i%2,'joint')
        (folder/'cost.json').write_text(json.dumps(result,indent=2)+'\n')
        print(i+1,[(k,v['success'],v['seconds'],v['bytes'],v['retained_bytes'])
                   for k,v in result.items()],flush=True)
        trials.append(result)
    for k in ('blood','siril'):
        hits=[r[k] for r in trials if r[k]['success']]
        if not hits:continue
        print(k,'complete',len(hits),'of',n,'distinct outputs',len(set(x['pixels'] for x in hits)))
        for key in ('seconds','bytes','retained_bytes'):
            values=[r[key] for r in hits]
            print(key,statistics.median(values),min(values),max(values),flush=True)
    return trials


def metrics(frames,stars,flux):
    if len(stars)<100:return {'common_stars':False}
    data={name:field_stack.stars(image,stars) for name,image in frames.items()}
    draw=np.random.default_rng(42).integers(len(flux),size=(2000,len(flux)))
    widths={key:field_stack.widths(x[3]) for key,x in data.items()}
    checks={}
    for name,(level,snr,scatter,_) in data.items():
        relative=level/flux
        delta=data['blood'][1]-snr
        limits=np.percentile(np.median(delta[draw],axis=1),[2.5,97.5])
        ratio=np.median(relative)
        both=np.isfinite(widths[name])&np.isfinite(widths['blood'])
        count=int(both.sum())
        checks[name+'_widths']=count>=50
        checks[name+'_snr']=bool(limits[1]>=0.)
        print(name,'flux',round(float(ratio),7),'sky',round(float(np.median(scatter)),5),
              'SNR',round(float(np.median(snr)),5),'paired SNR gain',
              np.round([np.median(delta),*limits],6),'width count',count)
        if name=='blood':checks['flux']=bool(abs(ratio-1.)<=.01)
        if count>=50:
            reference=np.median(widths[name][both])
            current=np.median(widths['blood'][both])
            print(name,'paired FWHM',np.round([reference,current],6),flush=True)
            if name=='spline':checks['resolution']=bool(current<=1.02*reference)
    return checks


def check_pixels(cli,images,master):
    summary=js.report(cli,'joint-field',images)
    expected,count=joint_stack.expected(images,summary)
    reference=fits.getdata(images[0])
    assert np.isfinite(master).all() and master.shape==expected.shape
    print('Support',np.unique(count,return_counts=True),'single samples',int((count==1).sum()),
          'different samples',int((master!=expected).sum()),flush=True)
    np.testing.assert_array_equal(master[count==1],reference[count==1])
    np.testing.assert_array_max_ulp(expected,master.astype('f4'),maxulp=1)


def siril_support(folder,n):
    # Diagnose the specific command against its own registered intermediates.
    # Do not impose this edge policy or its output range on the other engines.
    planes=sorted(folder.glob('r_field_*.fit'))
    assert len(planes)==n
    values=np.stack([fits.getdata(f).astype(float) for f in planes])
    count=np.count_nonzero(values,axis=0)
    mean=(values.sum(axis=0)/np.maximum(1,count)).astype('f4')
    actual=fits.getdata(folder/'average.fit')
    print('Siril exact zeros in registered samples',int((values==0).sum()),
          'negative nonzero means',int((mean<0).sum()),
          'negative output',int((actual<0).sum()),
          'differences against nonnegative nonzero mean',int((actual!=np.maximum(mean,0)).sum()),
          flush=True)
    return actual.astype(float)*65535.


def experiment(cli,siril,dets,root,n):
    images=[r[0]/'input.fit' for r in dets]
    # Run both commands on identical, untouched copies before reading either result.
    before=[omega.sha(p) for p in images]
    costs=paired(cli,siril,images,root,n)
    checks={k+'_complete':all(t[k]['success'] for t in costs) for k in costs[0]}
    if not checks['blood_complete']:return checks
    checks['repeatable']=len(set(t['blood']['pixels'] for t in costs))==1
    coverage=set()
    results=joint_fields.assess(cli,dets,coverage)
    checks['geometry']=all(results)
    checks['corners']=len(coverage)==4
    ties=js.report(cli,'joint-pairs',images)
    stars,flux=common(dets,ties)
    arrays={'blood':fits.getdata(root/'1'/'blood.fit')}
    check_pixels(cli,images,arrays['blood'])
    print('Blood negative output',int((arrays['blood']<0).sum()),flush=True)
    arrays.update(affine=linear_stack(images,ties),spline=sky_reference(dets))
    seen=set()
    for i,t in enumerate(costs,1):
        row=t['siril']
        if not row['success'] or row['pixels'] in seen:continue
        where=root/str(i)
        native=fits.getdata(images[0]).astype(float)
        exported=fits.getdata(where/'r_field_00001.fit').astype(float)*65535.
        delta=np.abs(native-exported)
        print('Siril reference abs p99.9 and max',np.percentile(delta,99.9),delta.max())
        assert np.isfinite(delta).all() and np.percentile(delta,99.9)<1e-4
        arrays['siril'+str(i)]=siril_support(where,len(images))
        seen.add(row['pixels'])
    checks.update(metrics(arrays,stars,flux))
    assert before==[omega.sha(p) for p in images]
    return checks


def geometry(cli,dets):
    # The joint estimator is coordinate free. With a solved input the
    # fitted model, chosen identities and residuals should be identical.
    plain=[folder/'input.fit' for folder,*_ in dets]
    solved=[folder/'solved.fit' for folder,*_ in dets]
    before=list(map(omega.sha,plain+solved))
    for mode in ('joint-field','joint-pairs'):
        assert js.report(cli,mode,plain)==js.report(cli,mode,solved),mode
    print('Solved and unsolved reports identical',flush=True)
    corners=set()
    tests=joint_fields.assess(cli,dets,corners)
    ties=js.report(cli,'joint-pairs',plain)
    stars,_=common(dets,ties)
    assert before==list(map(omega.sha,plain+solved))
    return dict(geometry=all(tests),corners=len(corners)==4,common_stars=len(stars)>=100)


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for key in ('cli','siril','cache','out'):
        arg.add_argument(key,type=Path)
    arg.add_argument('--split',choices=['development','validation','rotated'],default='development')
    arg.add_argument('--stage',choices=['sources','geometry','paired'],default='paired')
    arg.add_argument('--fetch',action='store_true')
    a=arg.parse_args()
    rows=products(a.split)
    table={'development':'tucanae','validation':'joint-holdout','rotated':'joint-rotated'}
    known=tucanae.BASE/(table[a.split]+'-sha256.json')
    cli,siril,cache,root=(p.resolve() for p in (a.cli,a.siril,a.cache,a.out))
    print('CLI',omega.sha(cli),'Siril',omega.sha(siril),'group',a.split,flush=True)
    root.mkdir()
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',FITSFixedWarning)
        hashes=tucanae.fetch_products(cache,rows,a.fetch,known)
        (root/'hashes.json').write_text(json.dumps(hashes,indent=2)+'\n')
        try:
            if a.stage=='sources':
                return
            detectors=extract(cache,rows,root/'sources')
            if a.stage=='geometry':
                checks=geometry(cli,detectors)
            else:
                checks=experiment(cli,siril,detectors,root,1 if a.split=='development' else 5)
            (root/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
            print('Failed checks',[k for k,v in checks.items() if not v],flush=True)
            assert all(checks.values())
        finally:
            assert all(omega.sha(cache/(k+'_flt.fits'))==v for k,v in hashes.items())


if __name__=='__main__':
    main()
