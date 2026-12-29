"""Check every sample of a registered mean against Astropy, SciPy and NumPy.

For current runs, read the matching calibrated report. This validates the
sampler given measured coefficients. Use flip.py for independent sky checks.
With --legacy-vote, reproduce the older peak vote and correlation experiment.
"""
from pathlib import Path
import collections
import csv
import hashlib
import json
import subprocess
import sys
import time

from astropy.io import fits
import numpy as np
from scipy.ndimage import affine_transform, gaussian_filter
from scipy.signal import fftconvolve

from bayer import reference


def sources(kind, root):
    rows=json.loads((Path(__file__).resolve().parents[1]/'tracking'/(kind+'.json')).read_text())
    if kind=='ls-her':
        rows=[(str(r['id'])+'.fits.fz',r['sha256'],r['role']) for r in rows if r['split']!='control']
    files=collections.defaultdict(list)
    for row in rows:
        path=root/row[0]
        assert hashlib.sha256(path.read_bytes()).hexdigest()==row[1]
        if row[2]=='Light Frame' and row[5]!=60:
            continue
        files[row[2][0]].append(path)
    if kind=='ls-her':
        files['L'].insert(0,files['L'].pop(1))
    return files


def peaks(a):
    # A sorted upper median instead of a histogram. The quantization
    # affects the faint cutoff only, far below these strong peaks.
    threshold=np.median(a)+2.5*a.std(dtype='f8')
    y,x=np.nonzero(a[1:-1,1:-1]>threshold)
    y+=1
    x+=1
    v=a[y,x]
    good=np.ones(v.size,dtype=bool)
    for j in [-1,0,1]:
        for i in [-1,0,1]:
            if i or j:
                good &= v>a[y+j,x+i]
    ordered=np.argsort(-v[good],kind='stable')[:100]
    return np.stack((y[good][ordered],x[good][ordered]),axis=1)


def offset(ref, image):
    # Keep the first vote to reach a tied maximum.
    delta=(image[None,:,:]-ref[:,None,:]).reshape(-1,2)
    keys=delta[:,0]*1000000+delta[:,1]
    _,labels,counts=np.unique(keys,return_inverse=True,return_counts=True)
    total=counts.max()
    winners=np.flatnonzero(counts==total)
    ends=np.zeros(len(counts),dtype=int)
    np.maximum.at(ends,labels,np.arange(len(labels)))
    return tuple(map(int,delta[ends[winners].min()]))


def sky(a):
    # FFT of the central 512 pixels after removal of broad illumination,
    # impulses and extreme peaks. This estimator shares no peak votes.
    h,w=a.shape
    part=a[h//2-256:h//2+256,w//2-256:w//2+256].astype('f8')
    med=np.median(part)
    sigma=max(1e-8,1.4826*np.median(np.abs(part-med)))
    limited=np.clip(part-med,-4*sigma,20*sigma)
    return gaussian_filter(limited,1.2)-gaussian_filter(limited,9)


def check(kind, root, result, cli=None, legacy=False):
    start=time.monotonic()
    files=sources(kind,root)
    assert len(files['L'])=={'ls-her':8,'holomon':353,'whirlpool':41}[kind]

    if kind=='whirlpool' and not legacy:
        # Keep the actual archive mismatch as the first two trials. Verify
        # input numbers, no artifact and then retry without either correction.
        assert list(files)==['L','B','F'] and len(files['B'])==len(files['F'])==1
        assert {fits.getval(p,'ISOSPEED') for p in files['L']}=={500}
        assert fits.getval(files['B'][0],'ISOSPEED')==200
        assert fits.getval(files['F'][0],'ISOSPEED')==23
        for role,position in [('F',43),('B',42)]:
            if cli is not None:
                result.parent.mkdir(parents=True,exist_ok=True)
                bad=result.resolve().with_suffix('.rejected.fit')
                resume=bad.with_suffix('.bmresume')
                assert not bad.exists() and not resume.exists()
                roles=''.join(k*len(paths) for k,paths in files.items())
                paths=[p.resolve() for group in files.values() for p in group]
                for command in [
                    ['calibrate',roles,'mean',bad,'--checkpoint='+str(resume),'--align'],
                    ['registration','shift','--roles='+roles],
                ]:
                    run=subprocess.run([cli,*command,*paths],cwd=bad.parent,
                                       capture_output=True,text=True,timeout=420)
                    assert run.returncode==1 and not run.stdout, run.stderr[:160]
                    assert f'Input {position} ' in run.stderr and 'ISOSPEED' in run.stderr, run.stderr[:160]
                    assert not bad.exists() and not resume.exists()
                print('Rejected before reduction and report at',position)
            del files[role]
        print('M51 after explicit exclusions, 41 lights, no calibration frames')
    rotated=kind=='holomon' and not legacy
    if rotated:
        assert files['L'][177].name=='hatp16b-275.fit'
        del files['L'][177]
    table=result.with_suffix('.csv')
    if cli is not None:
        # Keep the original file order within each role. All three groups
        # use the same calibration pixel statistics independent of ordering.
        dest=result.resolve()
        dest.parent.mkdir(parents=True,exist_ok=True)
        assert not dest.exists() and not table.exists()
        flags=['--masters=median:median:median:night'] if kind=='ls-her' else []
        roles=''.join(k*len(paths) for k,paths in files.items())
        paths=[p.resolve() for group in files.values() for p in group]
        subprocess.run([cli,'calibrate',roles,'mean',dest,*flags,
                        '--similarity' if rotated else '--align',*paths],
                       cwd=dest.parent,check=True,timeout=420)
        if legacy or kind=='whirlpool':
            inputs=[p.resolve() for p in files['L']]
        else:
            inputs=['--roles='+roles,*flags,*paths]
        report=subprocess.run([cli,'registration','similarity' if rotated else 'shift',*inputs],
                              cwd=dest.parent,stdout=subprocess.PIPE,check=True,timeout=420)
        with table.open('xb') as out:
            out.write(report.stdout)
    if not legacy:
        with table.open() as f:
            models=list(csv.DictReader(f))
        assert len(models)==len(files['L'])
        assert [int(r['light']) for r in models]==list(range(1,len(models)+1))
        assert models[0]['status']=='reference'
        assert all(r['status']=='matched' for r in models[1:])
        assert all((float(r['a'])<0)==(rotated and i>=177) for i,r in enumerate(models))
    print('FITS SHA-256',hashlib.sha256(result.read_bytes()).hexdigest())

    def median(role):
        if not files[role]:
            return 0
        data=np.stack([fits.getdata(f).astype('f4') for f in files[role]])
        return np.median(data,axis=0,overwrite_input=True)

    bias=median('B') if files['F'] or not files['D'] else 0
    subtract=median('D') if files['D'] else bias
    scale=1
    if files['F']:
        flat=median('F')-bias
        assert np.min(flat)>0
        scale=(flat.astype('f8')/flat.mean(dtype='f8')).astype('f4')

    actual=fits.getdata(result)
    total=np.zeros(actual.shape,dtype='f8')
    h,w=actual.shape[-2:]
    counts=np.zeros((h,w),dtype='u2')
    offsets=[]
    differences=[]
    for k,path in enumerate(files['L']):
        data,header=fits.getdata(path,header=True)
        light=(data.astype('f4')-subtract)/scale
        if kind=='whirlpool':
            light=reference(light,header)
        if not legacy:
            r=models[k]
            a,b,dx,dy=map(float,(r['a'],r['b'],r['dx_px'],r['dy_px']))
            offsets.append((dy,dx))
            if rotated:
                assert light.ndim==2
                moved=affine_transform(light,[[a,b],[-b,a]],offset=(dy,dx),
                                       order=1,mode='constant',cval=np.nan,prefilter=False)
                good=np.isfinite(moved)
                total[good]+=moved[good]
                counts[good]+=1
            else:
                assert a==1 and b==0 and dx.is_integer() and dy.is_integer()
                dy,dx=int(dy),int(dx)
                y0,y1=max(0,-dy),min(h,h-dy)
                x0,x1=max(0,-dx),min(w,w-dx)
                total[...,y0:y1,x0:x1]+=light[...,y0+dy:y1+dy,x0+dx:x1+dx]
                counts[y0:y1,x0:x1]+=1
            if (k+1)%50==0:
                print('Independently resampled',k+1)
            continue
        channel=light[1] if light.ndim==3 else light
        points=peaks(channel)
        patch=sky(channel)
        if k==0:
            fixed=points
            first=patch[::-1,::-1]
            dy,dx=0,0
        else:
            dy,dx=offset(fixed,points)
        offsets.append((dy,dx))
        corr=fftconvolve(patch,first,mode='same')
        match=np.array(np.unravel_index(np.argmax(corr),corr.shape))-256
        differences.append(np.linalg.norm(match-[dy,dx]))
        y0,y1=max(0,-dy),min(h,h-dy)
        x0,x1=max(0,-dx),min(w,w-dx)
        total[...,y0:y1,x0:x1]+=light[...,y0+dy:y1+dy,x0+dx:x1+dx]
        counts[y0:y1,x0:x1]+=1
    assert counts.min()>=1
    want=(total/counts).astype('f4')
    mismatch=np.count_nonzero(actual!=want)
    print(kind,'aligned',len(offsets),'observed range (dy,dx)',np.min(offsets,axis=0),np.max(offsets,axis=0))
    if legacy:
        print('Independent central correlation pixel discrepancy median p95 max',np.percentile(differences,[50,95,100]),
              'within 1.5 px',np.count_nonzero(np.array(differences)<=1.5),'of',len(offsets))
    print('samples',actual.size,'unequal',mismatch,'max abs',np.max(np.abs(actual-want)),
          'elapsed s',round(time.monotonic()-start,3))
    assert np.isfinite(actual).all() and actual.shape==want.shape
    if rotated:
        np.testing.assert_array_max_ulp(actual.astype('f4'),want,maxulp=1)
    else:
        assert mismatch==0
    if kind=='whirlpool':
        assert sources(kind,root)['L']==files['L']


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    legacy=sys.argv[-1]=='--legacy-vote'
    if legacy:
        sys.argv.pop()
    if len(sys.argv) not in (4,5) or sys.argv[1] not in ('ls-her','whirlpool','holomon'):
        raise SystemExit('Usage: registered_nights.py FIELD ROOT RESULT.fit [CLI] [--legacy-vote]')
    check(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]),
          Path(sys.argv[4]).resolve() if len(sys.argv)==5 else None,legacy)
