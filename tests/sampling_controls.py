"""Development-only interpolation comparison on two independent fields."""
import argparse
import json
from pathlib import Path

from astropy.io import fits
import numpy as np
from scipy import ndimage

import field
import field_sampling as base
import field_stack
import omega
import tucanae

LOCAL=('compact','quartic','sixth','cubic6','cardinal8','lanczos4','lanczos5',
       'd4mid','d6mid','compactmid','cardinalmid','lanczosmid')
TAPS={'compact':3,'quartic':2,'sixth':3,'cubic6':3,'cardinal8':4,'lanczos4':4,'lanczos5':5,
      'd4mid':3,'d6mid':4,'compactmid':3,'cardinalmid':4,'lanczosmid':4}


def weights(t,method):
    t=np.asarray(t,dtype='f8').reshape(-1,1)
    n=TAPS[method]
    k=np.arange(1-n,n+1)
    if method.endswith('mid'):
        if method=='d4mid':
            w=base.weights(t,'hermite')
        elif method=='d6mid':
            e=np.eye(8)
            m=(.75*(e[4:6]-e[2:4])-.15*(e[5:7]-e[1:3])+(e[6:8]-e[0:2])/60)
            w=((1-t)**2*(1+2*t)*e[3]+t*t*(3-2*t)*e[4]
               +t*(1-t)**2*m[0]+t*t*(t-1)*m[1])
        else:
            w=weights(t,dict(compactmid='compact',cardinalmid='cardinal8',lanczosmid='lanczos4')[method])
        a=.25 if method in ('cardinalmid','lanczosmid') else .5
        w[:,n-2:n+2]+=a*(t*(1-t))**2*np.array([-1,1,1,-1])
        return w
    if method=='compact':
        return base.weights(t,'compact')
    if method in ('quartic','sixth','cubic6'):
        w=base.weights(t,'keys' if method!='cubic6' else 'hermite')
        if method=='quartic':
            # At the midpoint this gives OpenCV-style cubic side lobes.
            # Unlike Keys with a=-.75 it reproduces ramps exactly.
            return w[:,1:5]+.5*(t*(1-t))**2*np.array([-1,1,1,-1])
        if method=='sixth':
            # Zero contribution through degree three on a uniform grid.
            return w+.25*(t*(1-t))**2*np.array([1,-3,2,2,-3,1])
        # First derivatives use fourth-order central differences.
        return w+.25*(t*(1-t))**2*np.array([0,-1,1,1,-1,0])
    if method=='cardinal8':
        # Solve the cardinal spline slope equations on the interior with
        # centered differences one sample in from each end.
        e=np.eye(2*n)
        rhs=3*(e[3:-1]-e[1:-3])
        rhs[0]-=.5*(e[2]-e[0])
        rhs[-1]-=.5*(e[-1]-e[-3])
        d=np.linalg.solve(4*np.eye(4)+np.eye(4,k=1)+np.eye(4,k=-1),rhs)
        return ((1-t)**2*(1+2*t)*e[3]+t*t*(3-2*t)*e[4]
                +t*(1-t)**2*d[1]+t*t*(t-1)*d[2])
    z=t-k
    w=np.sinc(z)*np.sinc(z/n)
    w/=w.sum(axis=1,keepdims=True)
    err=t[:,0]-np.sum(w*k,axis=1)
    w[:,n-1]-=err
    w[:,n]+=err
    return w


def invariants():
    t=np.linspace(0,1,1025)
    for name in LOCAL:
        radius=TAPS[name]
        w=weights(t,name)
        def same(a,b):
            np.testing.assert_allclose(a,b,rtol=0,atol=3e-15)
        same(w.sum(axis=1),1)
        same(w@np.arange(1-radius,radius+1),t)
        same(w[0],np.eye(2*radius)[radius-1])
        same(w,w[::-1,::-1])


def sample(data,uv,method):
    n=TAPS[method]
    k=np.arange(1-n,n+1)
    ans=np.empty(len(uv))
    assert uv.min()>=n-1 and uv.max()<min(data.shape)-n
    for start in range(0,len(uv),16384):
        part=slice(start,start+16384)
        u,v=uv[part].T
        x,y=u.astype(int),v.astype(int)
        col=x[:,None]+k
        row=y[:,None]+k
        values=data[row[:,:,None],col[:,None,:]]
        ans[part]=np.einsum('ijk,ij,ik->i',values,weights(v-y,method),weights(u-x,method))
    return ans.astype('f4')


def compare(cli,root,pair,comparison):
    a,b=pair
    images=[root/key/'input.fit' for key in pair]
    before=[omega.sha(p) for p in images]
    raw,src=map(fits.getdata,images)
    rows=field.table(cli,'star-pairs',*images)[0]
    xy,uv=[np.array([[float(r[k]) for k in cols] for r in rows]) for cols in [('x','y'),('u','v')]]
    points,q=field_stack.external_points(root,a,b,xy,uv,True)
    inner=lambda v:((v>16)&(v<997)).all(axis=1)
    take=inner(points)&inner(q)
    points,q=points[take],q[take]
    r=field.table(cli,'star-field',*images)[0][1]
    matrix=np.array([[float(r[k+s]) for k in 'uv'] for s in ('0','x','y','xx','xy','yy')])
    dy,dx=np.mgrid[-7:8,-7:8]
    i,j=np.rint(points).astype(int).T
    samples=np.unique(((j[:,None,None]+dy)*raw.shape[1]+i[:,None,None]+dx).ravel())
    coords=np.column_stack([samples%raw.shape[1],samples//raw.shape[1]])
    star=field.design(coords)@matrix
    sky=base.sky_grid(root,a,b,coords)
    fields={}
    for name in ('sky',*LOCAL):
        shifted=base.sample(src,sky,'spline') if name=='sky' else sample(src,star,name)
        image=np.full(raw.shape,np.nan)
        values=(raw.ravel()[samples].astype('f8')+shifted)*.5
        image.ravel()[samples]=values if name=='sky' else values.astype('f4')
        fields[name]=field_stack.stars(image,points)
    if comparison:
        exported=fits.getdata(comparison/'r_field_00001.fit').astype(float)*65535
        assert np.percentile(np.abs(raw-exported),99.9)<.001
        fields['siril']=field_stack.stars(fits.getdata(comparison/'average.fit').astype(float)*65535,points)
    f,g=field_stack.stars(raw,points)[0],field_stack.stars(src,q)[0]
    valid=(f>0)&(g>0)
    for data in fields.values():
        valid&=(data[2]>0)&np.isfinite(data[1])
    widths={key:field_stack.widths(x[3]) for key,x in fields.items()}
    active=np.logical_and.reduce([np.isfinite(w) for w in widths.values()])
    assert valid.sum()>=100 and active.sum()>=50
    result=dict(pair=pair,stars=int(valid.sum()),widths=int(active.sum()),metrics={})
    idx=np.random.default_rng(42).integers(valid.sum(),size=(2000,valid.sum()))
    for key,(flux,snr,sky,_) in fields.items():
        ratio=float(np.median((2*flux/(f+g))[valid]))
        width=float(np.median(widths[key][active])/np.median(widths['sky'][active]))
        marginal=dict(ratio=ratio,width=width,snr=float(np.median(snr[valid])))
        failed=[]
        if abs(ratio-1)>.01: failed.append('aperture')
        if width>1.02: failed.append('width')
        for ref in ('sky','siril','compact'):
            if ref in fields:
                change=snr[valid]-fields[ref][1][valid]
                ci=np.percentile(np.median(change[idx],axis=1),[2.5,97.5])
                marginal[ref]=ci.tolist()
                if ref!='compact' and ci[1]<0:
                    failed.append(ref)
        marginal['failed']=failed
        result['metrics'][key]=marginal
    assert before==[omega.sha(p) for p in images]
    return result


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for key in ('cli','tucanae','omega','dither','out'):
        arg.add_argument(key,type=Path)
    a=arg.parse_args()
    invariants()
    a.out.mkdir()
    tests=[(a.tucanae/str(j),p[:2],a.tucanae/str(j)/'0')
           for j,p in enumerate(tucanae.manifest('development')[1],1)]
    tests+=[(a.omega,p,a.dither if i==0 else None) for i,p in enumerate(field.DEVELOPMENT)]
    for i,(folder,pair,other) in enumerate(tests):
        results=compare(a.cli.resolve(),folder,pair,other)
        (a.out/f'{i}.json').write_text(json.dumps(results,indent=2))
        print(pair[1],{k:v['failed'] for k,v in results['metrics'].items() if k in LOCAL},flush=True)


if __name__=='__main__':
    main()
