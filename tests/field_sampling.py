"""Paired, independent numerical controls for WFC3/IR star-pattern sampling."""
import argparse
import json
from pathlib import Path
import subprocess
import warnings

from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
import numpy as np
from scipy import ndimage
import passband

import field
import field_stack
import omega


LOCAL=('keys','hermite','compact','lanczos')
OFFSETS=np.arange(-2,4)


def weights(t,method):
    t=np.asarray(t,dtype='f8').reshape(-1,1)
    if method=='passband':
        return passband.weights(t)
    if method=='lanczos':
        delta=t-OFFSETS
        w=np.sinc(delta)*np.sinc(delta/3)
        w/=w.sum(axis=1,keepdims=True)
        error=t[:,0]-np.sum(w*OFFSETS,axis=1)
        w[:,2]-=error
        w[:,3]+=error
        return w
    basis=np.eye(6)
    if method=='compact':
        rhs=3*(basis[3:5]-basis[1:3])-.5*(basis[2:6:3]-basis[0:4:3])
        d=np.linalg.solve([[4,1],[1,4]],rhs)
    elif method=='hermite':
        d=np.array([[1,-8,0,8,-1,0],[0,1,-8,0,8,-1]],float)/12
    else:
        assert method=='keys'
        d=.5*(basis[3:5]-basis[1:3])
    return ((1-t)**2*(1+2*t)*basis[2]+t*t*(3-2*t)*basis[3]
            +t*(1-t)**2*d[0]+t*t*(t-1)*d[1])


def formulas():
    t=np.linspace(0,1,1001)
    for method in LOCAL:
        w=weights(t,method)
        np.testing.assert_allclose(w.sum(axis=1),1,atol=2e-15,rtol=0)
        np.testing.assert_allclose(w@OFFSETS,t,atol=2e-15,rtol=0)
        np.testing.assert_allclose(w[0],np.eye(6)[2],atol=2e-15,rtol=0)
        np.testing.assert_allclose(w,w[::-1,::-1],atol=2e-15,rtol=0)


def sample(data,uv,method):
    u,v=uv.T
    assert u.min()>=3 and v.min()>=3 and max(u.max(),v.max())<=1010
    if method=='spline':
        return ndimage.map_coordinates(data.astype('f8'),[v,u],order=3,mode='nearest')
    offsets=np.arange(-3,5) if method=='passband' else OFFSETS
    assert u.max()+offsets[-1]<data.shape[1] and v.max()+offsets[-1]<data.shape[0]
    out=np.empty(len(u))
    for k in range(0,len(u),32768):
        sl=slice(k,k+32768)
        x,y=u[sl].astype(int),v[sl].astype(int)
        ix=x[:,None]+offsets
        iy=y[:,None]+offsets
        values=data[iy[:,:,None],ix[:,None,:]]
        a=weights(u[sl]-x,method)
        b=weights(v[sl]-y,method)
        out[sl]=np.einsum('ijk,ij,ik->i',values,b,a)
    return out.astype('f4')


def sky_grid(root,a,b,xy):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',FITSFixedWarning)
        ref,src=[WCS(fits.getheader(root/k/'solved.fit')) for k in (a,b)]
        return src.all_world2pix(ref.all_pix2world(xy,0),0,tolerance=1e-10,maxiter=100)


def interval(delta,draws):
    q=np.percentile(np.median(delta[draws],axis=1),[2.5,97.5])
    return [round(float(v),5) for v in q]


def trial(cli,root,pair,folder,op,comparison):
    a,b=pair
    images=[root/key/'input.fit' for key in pair]
    before=[omega.sha(p) for p in images]
    raw,src=map(fits.getdata,images)
    assert all(not WCS(fits.getheader(p)).has_celestial for p in images)
    for pixels,key in zip((raw,src),pair):
        np.testing.assert_array_equal(pixels,fits.getdata(root/key/'solved.fit'))
    rows,_,_=field.table(cli,'star-pairs',*images)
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
    maps={'stars':field.design(coords)@matrix,'sky':sky_grid(root,a,b,coords)}
    target=folder/(a+'-'+b+'.fit')
    subprocess.run([cli,'stack','mean',target,'--star-field',*images],check=True,timeout=60)
    native=fits.getdata(target)
    fields={}
    for geometry,where in maps.items():
        for method in (*LOCAL,'passband','spline'):
            shifted=sample(src,where,method)
            values=(raw.ravel()[samples].astype('f8')+shifted)*.5
            if geometry=='stars' and method==op:
                np.testing.assert_array_max_ulp(values.astype('f4'),native.ravel()[samples].astype('f4'),maxulp=1)
            img=np.full(raw.shape,np.nan)
            img.ravel()[samples]=values if method=='spline' else values.astype('f4')
            fields[geometry+'_'+method]=field_stack.stars(img,points)
    if comparison:
        exported=fits.getdata(comparison/'r_field_00001.fit').astype(float)*65535
        assert np.percentile(np.abs(raw-exported),99.9)<.001
        fields['siril']=field_stack.stars(fits.getdata(comparison/'average.fit').astype(float)*65535,points)
    f=field_stack.stars(raw,points)[0]
    g=field_stack.stars(src,q)[0]
    valid=(f>0)&(g>0)
    for data in fields.values():
        valid&=(data[2]>0)&np.isfinite(data[1])
    assert valid.sum()>=100
    widths={key:field_stack.widths(x[3]) for key,x in fields.items()}
    active=np.logical_and.reduce([np.isfinite(w) for w in widths.values()])
    assert active.sum()>=50
    result=dict(pair=pair,stars=int(valid.sum()),widths=int(active.sum()),samples=len(samples),metrics={})
    idx=np.random.default_rng(42).integers(valid.sum(),size=(2000,valid.sum()))
    for key,(flux,snr,sky,_) in fields.items():
        ratio=np.median((2*flux/(f+g))[valid])
        metric=dict(flux=round(float(ratio),7),snr=round(float(np.median(snr[valid])),4),
                    fwhm=round(float(np.median(widths[key][active])),5),
                    sky=round(float(np.median(sky[valid])),5))
        for ref in ('stars_keys','stars_spline','sky_spline','siril'):
            if ref in fields:
                metric['vs_'+ref]=interval((snr-fields[ref][1])[valid],idx)
        result['metrics'][key]=metric
    assert before==[omega.sha(p) for p in images]
    print(a,b,'samples',len(samples),'mask',int(valid.sum()),int(active.sum()),flush=True)
    for key,metric in result['metrics'].items():
        print(key,metric['flux'],metric['snr'],metric['fwhm'],metric['vs_sky_spline'],metric.get('vs_siril',''),flush=True)
    return result


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for key in ('cli','observations','work'):
        arg.add_argument(key,type=Path)
    arg.add_argument('--compare',type=Path,help='Optional single development dither from field_siril.py --mode stars')
    arg.add_argument('--sampler',choices=(*LOCAL,'passband'),default='passband')
    a=arg.parse_args()
    formulas()
    cli=a.cli.resolve(strict=True)
    out=a.work.resolve()
    out.mkdir()
    print('CLI',omega.sha(cli),'test',omega.sha(__file__),flush=True)
    results=[trial(cli,a.observations,p,out,a.sampler,a.compare if i==0 else None)
             for i,p in enumerate(field.DEVELOPMENT)]
    (out/'measurements.json').write_text(json.dumps(results,indent=2))


if __name__=='__main__':
    main()
