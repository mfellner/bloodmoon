"""Evaluate the two full-overlap Holomon stacks in the same detector coordinates.

This measures relative stellar profiles and local contrast on the public
development night. It cannot measure absolute magnitudes or true color.
"""
import argparse
import json
from pathlib import Path

from astropy.io import fits
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

from flip import detections, measure
from flip_siril import flat_scales, models, sha, write
from registered_nights import sources

# Common intersection with a margin on both sides of the flip.
X0,X1,Y0,Y1=480,1632,288,1184
Y,X=np.indices((45,45))-22


def scatter(a):
    return 1.4826*np.median(np.abs(a-np.median(a)))


def stars(raw):
    groups=sources('holomon',raw)
    def master(key):
        return np.median([fits.getdata(f).astype('f4') for f in groups[key]],axis=0)
    flat=master('F')-master('B')
    gain=(flat.astype('f8')/flat.mean(dtype='f8')).astype('f4')
    reference=(fits.getdata(groups['L'][0]).astype('f4')-master('D'))/gain
    anchors=detections(reference,np.empty((0,2)))
    tree=cKDTree(anchors)
    points=[]
    for (x,y),d in zip(anchors,tree.query(anchors,k=2)[0][:,1]):
        if d<25 or not (X0+24<=x<X1-24 and Y0+24<=y<Y1-24):
            continue
        p=measure(reference,x,y)
        if p is not None:
            points.append(p)
    # Independent reference-only blank locations. Mask detected sources.
    y,x=np.mgrid[Y0+24:Y1-24:48,X0+24:X1-24:48]
    grid=np.stack([x.ravel(),y.ravel()],axis=1)
    blanks=grid[tree.query(grid)[0]>34]
    return np.array(points),blanks,flat_scales(flat)


def aperture(a,point):
    x,y=np.rint(point).astype(int)
    patch=a[y-22:y+23,x-22:x+23]
    r=(X+x-point[0])**2+(Y+y-point[1])**2
    sky=np.median(patch[(r>=16**2)&(r<=22**2)])
    flux=np.sum(patch[r<=12**2]-sky)
    return flux,sky,patch


def profile(a,p):
    flux,sky,image=aperture(a,p)
    x,y=np.rint(p).astype(int)
    mask=X*X+Y*Y<=12**2
    noise=max(0.1,scatter(image[~mask]))
    def residual(v):
        floor,amp,dx,dy,width=v
        r=(X[mask]-dx)**2+(Y[mask]-dy)**2
        return floor+amp*np.exp(-0.5*r/width**2)-image[mask]

    fit=least_squares(residual,[sky,image[22,22]-sky,0.,0.,3.],loss='soft_l1',f_scale=2*noise)
    _,amp,dx,dy,width=fit.x
    assert fit.success and amp>0 and flux>0 and 1<width<7.5 and np.hypot(dx,dy)<4
    return flux,width*np.sqrt(8*np.log(2)),x+dx,y+dy


def evaluate(file,scale,points,blanks):
    a=fits.getdata(file).astype('f8')*scale
    assert a.shape==(1288,1688) and np.isfinite(a).all()
    field=a[Y0:Y1,X0:X1]
    blocks=field.reshape((14,64,18,64))
    levels=np.median(blocks,axis=(1,3))
    blank=np.array([aperture(a,p)[0] for p in blanks])
    profiles=np.array([profile(a,p) for p in points])
    out=dict(sha=sha(file),sky=float(np.median(levels)),sky_scatter=float(scatter(levels)),
             blank_sigma=float(scatter(blank)),width=float(np.median(profiles[:,1])),
             flux=float(np.median(profiles[:,0])),snr=float(np.median(profiles[:,0])/scatter(blank)))
    return profiles,blank,out


def ratios(b,s,bsky,ssky):
    def one(j,k):
        flux=np.median(b[j,0]/s[j,0])
        return (flux,np.median(b[j,1]/s[j,1]),flux*scatter(ssky[k])/scatter(bsky[k]))
    rng=np.random.default_rng(20261228)
    reps=[one(rng.integers(len(b),size=len(b)),rng.integers(len(bsky),size=len(bsky)))
          for _ in range(3000)]
    value=one(slice(None),slice(None))
    return {k:[float(v),*np.percentile(series,[2.5,97.5]).tolist()]
            for k,v,series in zip(('flux','width','snr'),value,zip(*reps))}


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    p=argparse.ArgumentParser()
    p.add_argument('raw',type=Path)
    p.add_argument('work',type=Path)
    args=p.parse_args()
    trial=args.work/'0'
    info=json.loads((args.work/'inputs.json').read_text())
    assert info['split']=='common' and not info['mask'] and info['trials']>=5
    assert json.loads((trial/'geometry.json').read_text())['matched_stacks']
    n=len(info['indices'])
    corners=np.array([[x,y,1.] for x in (X0,X1-1) for y in (Y0,Y1-1)]).T
    for m in models(trial/'calibrated.csv',trial/'pp_light_.seq').values():
        coords=m@corners
        assert len(m)==n and (coords[:,:2,:]>1).all()
        assert (coords[:,0,:]<1686).all() and (coords[:,1,:]<1286).all()
    points,blanks,scales=stars(args.raw)
    assert len(points)>=12 and len(blanks)>=200
    output=dict(stars=len(points),blanks=len(blanks),frames=n)
    for name in ('blood','siril'):
        stats=[json.loads((args.work/str(i)/(name+'.json')).read_text()) for i in range(info['trials'])]
        assert all(r['exit']==0 and r.get('registered',n)==n for r in stats)
        timing={}
        for key in ('seconds','peak_rss','generated_bytes','allocated_bytes','generated_files','negative_warnings'):
            if key in stats[0]:
                timing[key]=np.percentile([r[key] for r in stats],[0,50,100]).tolist()
        output[name+'_trials']=timing

    b,bs,output['blood']=evaluate(trial/'blood.fit',1,points,blanks)
    s,ss,output['siril']=evaluate(trial/'average.fit',65535,points,blanks)
    output['ratios']=ratios(b,s,bs,ss)
    output['median_separation']=float(np.median(np.linalg.norm(b[:,2:]-s[:,2:],axis=1)))
    # Keep both the observed detector-scale values and this diagnostic.
    output['flat_normalization']=scales
    output['flux_ratio_common_scale']=(np.array(output['ratios']['flux'])*
                                       scales['center']/scales['whole']).tolist()
    print(json.dumps(output,indent=2))
    write(args.work/'quality.json',output)
    with (args.work/'stars.csv').open('x') as table:
        np.savetxt(table,np.column_stack([points,b,s]),delimiter=',',
                   header='ref_x,ref_y,blood_flux,blood_fwhm,blood_x,blood_y,siril_flux,siril_fwhm,siril_x,siril_y',comments='')


if __name__=='__main__':
    main()
