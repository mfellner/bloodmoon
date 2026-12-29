"""Reproduce a field mean with NumPy and measure stars excluded from all fits."""
import argparse
from pathlib import Path
import re
import subprocess
import warnings

from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS
import numpy as np
from scipy.optimize import least_squares

import field
import omega


def run(cli,*args,ok=True):
    p=subprocess.run(['/usr/bin/time','-l',cli,*args],text=True,capture_output=True,timeout=90)
    if (p.returncode==0)!=ok:
        raise RuntimeError([args[0],p.stderr[:120]])
    return (float(re.search(r'([.0-9]+) real',p.stderr)[1]),
            int(re.search(r'(\d+)\s+maximum resident set size',p.stderr)[1]))


def independent(a,b,c,spline=False):
    y,x=np.indices(a.shape,dtype='f8')
    u,v=np.einsum('ijk,kl->lij',np.stack([1+x*0,x,y,x*x,x*y,y*y],axis=-1),c)
    valid=(u>=-1e-6)&(v>=-1e-6)&(u<=a.shape[1]-1+1e-6)&(v<=a.shape[0]-1+1e-6)
    # Independent separable Keys convolution kernel with a = -1/2.
    # Work in distances from each tap, without using the application polynomial.
    def axis(t,size):
        t=t.clip(0,size-1)
        if spline:
            # Cubic Hermite basis. Solve for the two interior slopes with
            # second-derivative continuity and centered outer slopes.
            e=np.eye(6)
            rhs=3*(e[3:5]-e[1:3])-.5*(e[2:6:3]-e[0:4:3])
            d=np.linalg.solve([[4,1],[1,4]],rhs)
            frac=t-t.astype(int)
            left,right=1-frac,frac
            h=(left**2*(1+2*right),right**2*(1+2*left),left**2*right,-right**2*left)
            for i,k in enumerate(range(-2,4)):
                w=h[0]*e[2,i]+h[1]*e[3,i]+h[2]*d[0,i]+h[3]*d[1,i]
                yield (t.astype(int)+k).clip(0,size-1),w
            return
        for k in (-1,0,1,2):
            pos=t.astype(int)+k
            r=np.abs(t-pos)
            weight=np.where(r<1,1+1.5*r**3-2.5*r**2,
                            np.where(r<2,2-4*r+2.5*r**2-.5*r**3,0))
            yield pos.clip(0,size-1),weight
    moved=np.zeros(a.shape)
    cols=list(axis(u,b.shape[1]))
    for j,wj in axis(v,b.shape[0]):
        for i,wi in cols:
            moved+=wi*wj*b[j,i]
    moved=moved.astype('f4')
    return np.where(valid,(a.astype(float)+moved)*.5,a).astype('f4'),valid


def stars(data,xy):
    # Fixed apertures in reference coordinates. Estimate local sky scatter
    # with a MAD in a 5–7 pixel annulus, including the actual crowding.
    dy,dx=np.mgrid[-7:8,-7:8]
    x,y=xy.T
    i,j=np.rint(x).astype(int),np.rint(y).astype(int)
    patches=data[j[:,None,None]+dy,i[:,None,None]+dx].astype('f8')
    u=(i-x)[:,None,None]+dx
    v=(j-y)[:,None,None]+dy
    r=u*u+v*v
    ring=np.where((r>=25)&(r<=49),patches,np.nan)
    bg=np.nanmedian(ring,axis=(1,2))
    sky=1.4826*np.nanmedian(np.abs(ring-bg[:,None,None]),axis=(1,2))
    b=patches-bg[:,None,None]
    flux=np.sum(np.where(r<=9,b,0),axis=(1,2))
    snr=flux/(np.maximum(1e-20,sky)*np.sqrt((r<=9).sum((1,2))))
    return flux,snr,sky,(u,v,b)


def widths(patches):
    u,v,b=patches
    result=[]
    for x,y,z in zip(u[:128],v[:128],b[:128]):
        take=x*x+y*y<=9
        dx=x[take]
        dy=y[take]
        data=z[take]/max(1e-12,z[take].max())
        def residual(p):
            flux,cx,cy,sigma,level=p
            d=(dx-cx)**2+(dy-cy)**2
            return level+flux*np.exp(-d/(2*sigma**2))-data
        fit=least_squares(residual,[1,0,0,1,0],bounds=([0,-1,-1,.3,-1],[4,1,1,3,1]),
                          max_nfev=100)
        result.append(fit.x[3]*np.sqrt(8*np.log(2)) if fit.success and not fit.active_mask.any() else np.nan)
    return np.array(result)


def compare(img,affine,a,b,points,q):
    inside=lambda x:(x.min(axis=1)>16)&(x.max(axis=1)<997)
    keep=inside(points)&inside(q)
    points,q=points[keep],q[keep]
    orig,_,_,_=stars(a,points)
    src,_,_,_=stars(b,q)
    before,s0,n0,patch0=stars(affine,points)
    after,s1,n1,patch1=stars(img,points)
    mask=(orig>0)&(src>0)&(n0>0)&(n1>0)
    assert mask.sum()>=100
    flux=np.median((after/((orig+src)*.5))[mask])
    diff=(s1-s0)[mask]
    rng=np.random.default_rng(42)
    idx=rng.integers(len(diff),size=(2000,len(diff)))
    ci=np.percentile(np.median(diff[idx],axis=1),[2.5,97.5])
    w0,w1=widths(patch0),widths(patch1)
    both=np.isfinite(w0)&np.isfinite(w1)
    print('stars',int(mask.sum()),'flux ratio',round(flux,6),'sky-only SNR',
          np.round([np.median(s[mask]) for s in (s0,s1)],3),'difference 95%',np.round(ci,3),
          'sky MAD sigma',np.round([np.median(s[mask]) for s in (n0,n1)],3),
          'FWHM',int(both.sum()),np.round([np.median(w[both]) for w in (w0,w1)],4))
    return abs(flux-1)<=.01 and ci[1]>=0 and both.sum()>=50


def external_points(root,a,b,xy,uv,stars):
    points,q=field.validation_points(root/a,root/b,xy,uv)
    if stars:
        from star_field import seed_exclusions
        from scipy.spatial import cKDTree
        ap,bp=seed_exclusions(root/a),seed_exclusions(root/b)
        use=(cKDTree(ap).query(points)[0]>5.2)&(cKDTree(bp).query(q)[0]>5.2)
        points,q=points[use],q[use]
        assert len(points)>=250
    return points,q


def stack(cli,root,out,a,b,extra,stars=False):
    method='star-field' if stars else 'field'
    flag='--'+method
    files=(root/a/'input.fit',root/b/'input.fit')
    pre=[omega.sha(p) for p in files]
    raw=[fits.getdata(p) for p in files]
    rows,_,_=field.table(cli,method,*files)
    r=rows[1]
    coeff=np.array([[float(r[k+suffix]) for k in 'uv'] for suffix in ('0','x','y','xx','xy','yy')])
    matches,_,_=field.table(cli,'star-pairs' if stars else 'pairs',*files)
    xy,uv=[np.array([[float(row[k]) for k in cols] for row in matches])
           for cols in [('x','y'),('u','v')]]
    train=np.array([row['role']=='fit' for row in matches])
    linear=np.zeros((6,2))
    linear[:3]=np.linalg.lstsq(field.design(xy[train])[:,:3],uv[train],rcond=None)[0]
    points,q=external_points(root,a,b,xy,uv,stars)
    product=out/(a+'-'+b+'.fit')
    elapsed,rss=run(cli,'stack','mean',product,flag,*files)
    predicted,valid=independent(*raw,coeff,stars)
    actual,h=fits.getdata(product,header=True)
    np.testing.assert_array_equal(actual[~valid],raw[0][~valid])
    np.testing.assert_array_max_ulp(predicted,actual.astype('f4'),maxulp=1)
    assert h['BMGRID']=='PROCESSED'
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',FITSFixedWarning)
        ref=WCS(fits.getheader(files[0]))
        result=WCS(h)
        grid=field.design(points)[:,1:3]
        np.testing.assert_allclose(ref.all_pix2world(grid,0),result.all_pix2world(grid,0),atol=1e-10,rtol=0)
    if stars:
        assert not any(key.startswith(('CTYPE','CRVAL','CRPIX','CD1_','CD2_')) for key in h)
    if extra:
        cp=out/'field.bmresume'
        for i in [1,2]:
            target=out/f'replay{i}.fit'
            run(cli,'resume','mean',cp,target,flag,*files)
            assert omega.sha(product)==omega.sha(target)
        failed=out/'unsafe.fit'
        run(cli,'resume','mean',cp,failed,'--align',*files,ok=False)
        assert not failed.exists()
        if stars:
            run(cli,'resume','mean',cp,failed,'--field',*files,ok=False)
            assert not failed.exists()
            run(cli,'stack','drizzle',failed,flag,*files,ok=False)
            assert not failed.exists()
            controls=[]
            for name,data in [('blank',np.zeros_like(raw[0])),
                              ('sparse',np.where(np.indices(raw[0].shape)[1]<100,raw[0],0))]:
                bad=out/(name+'.fit')
                fits.writeto(bad,data)
                controls.append(bad)
        else:
            controls=[root/b for b in ('blank.fit','wrong.fit','sparse.fit','nowcs.fit','stale.fit')]
        for bad in controls:
            run(cli,'stack','mean',failed,flag,files[0],bad,ok=False)
            assert not failed.exists()
        # Force the in-memory path through two horizontal reflections.
        recipe=out/'identity.txt'
        recipe.write_text('mirror\nmirror\n')
        memory=out/'memory.fit'
        run(cli,'stack','mean',memory,flag,'@'+str(recipe),*files)
        np.testing.assert_array_equal(fits.getdata(memory),actual)
        median=out/'median.fit'
        run(cli,'stack','median',median,flag,'@'+str(recipe),*files)
        np.testing.assert_array_equal(fits.getdata(median),actual)
        dark=out/'dark.fit'
        fits.writeto(dark,np.zeros_like(raw[0]),fits.getheader(files[0]))
        calibrated=out/'calibrated.fit'
        run(cli,'calibrate','LLD','mean',calibrated,flag,*files,dark)
        np.testing.assert_array_equal(fits.getdata(calibrated),actual)
        if stars:
            # The reference sets the output grid even when the other light
            # has no WCS. A solved source must never supply a missing grid.
            for k,name in enumerate(('ref-only','source-only')):
                inputs=list(files)
                inputs[k]=inputs[k].with_name('solved.fit')
                mixed=out/(name+'.fit')
                run(cli,'stack','mean',mixed,flag,*inputs)
                data,head=fits.getdata(mixed,header=True)
                np.testing.assert_array_equal(data,actual)
                if k:
                    assert not any(key.startswith(('CTYPE','CRVAL','CRPIX','CD1_','CD2_')) for key in head)
                else:
                    with warnings.catch_warnings():
                        warnings.simplefilter('ignore',FITSFixedWarning)
                        native=WCS(fits.getheader(inputs[0]))
                        sky=WCS(head)
                        assert native.has_celestial and sky.has_celestial
                        np.testing.assert_allclose(sky.all_pix2world(grid,0),native.all_pix2world(grid,0),
                                                   atol=1e-10,rtol=0)

            # A nonzero artificial detector pattern must change the
            # registration inputs. Compare to independent float32 subtraction.
            y,x=np.indices(raw[0].shape)
            signal=(3+(x%64)*.08+(y%31)*.17).astype('f4')
            bias=out/'pattern.fit'
            fits.writeto(bias,signal)
            corrected=[out/'corrected-a.fit',out/'corrected-b.fit']
            for frame,path in zip(raw,corrected):
                fits.writeto(path,(frame-signal).astype('f4'))
            def report(*inputs):
                return subprocess.check_output([cli,'registration',method,*inputs],timeout=60).strip()
            rows=report('--roles=DLL',bias,*files)
            assert rows==report(*corrected) and rows!=report(*files)
            reference=out/'corrected.fit'
            run(cli,'stack','mean',reference,flag,*corrected)
            product2=out/'pattern-removed.fit'
            run(cli,'calibrate','DLL','mean',product2,flag,bias,*files)
            np.testing.assert_array_equal(fits.getdata(reference),fits.getdata(product2))
            assert not np.array_equal(fits.getdata(product2),actual)
            print('Mixed WCS, nonzero detector subtraction and calibrated report passed')
    assert pre==[omega.sha(p) for p in files]
    print(a,b,'covered',int(valid.sum()),'sample differences',int((predicted!=actual).sum()),
          'seconds',elapsed,'peak bytes',rss,'SHA-256',omega.sha(product))
    affine,_=independent(*raw,linear,stars)
    return compare(actual,affine,*raw,points,q)


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('observations',type=Path)
    arg.add_argument('work',type=Path)
    arg.add_argument('--split',choices=['development','validation'],required=True)
    arg.add_argument('--star-field',action='store_true',help='Point observations to a star_field.py output directory')
    args=arg.parse_args()
    cli=args.cli.resolve(strict=True)
    root=args.observations.resolve() if args.star_field else args.observations.resolve()/args.split
    folder=args.work.resolve()/args.split
    folder.mkdir(parents=True)
    dev=args.split=='development'
    pairs=field.DEVELOPMENT if dev else field.VALIDATION
    print('CLI',omega.sha(cli),'test',omega.sha(__file__))
    results=[stack(cli,root,folder,*pair,dev and i==0,args.star_field) for i,pair in enumerate(pairs)]
    assert all(results),results


if __name__=='__main__':
    main()
