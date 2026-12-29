"""Spatial checks for independent HST error planes, second differences and star widths."""
import csv
import io

import numpy as np
from scipy.optimize import least_squares


def quadrants(z):
    h,w = z.shape
    for top,bottom in ((0,h//2),(h//2,h)):
        for left,right in ((0,w//2),(w//2,w)):
            yield np.s_[top:bottom,left:right]


def mad(values):
    return float(1.4826022185*np.median(np.abs(values-np.median(values))))


def axes(z,err,dq):
    a = z.astype('f8')
    e = err.astype('f8')
    good = (dq==0)&(e>0)
    report = dict(sites=int(good.sum()),scatter=mad(a[good]),std=float(np.std(a[good])),
                  median_err=float(np.median(e[good])))
    for label,u,v,ok in (('horizontal',a,e,good),('vertical',a.T,e.T,good.T)):
        keep = ok[:,2:]&ok[:,1:-1]&ok[:,:-2]
        diff = np.diff(u,n=2,axis=1)[keep]
        se = np.sqrt(v[:,2:]**2+4*v[:,1:-1]**2+v[:,:-2]**2)[keep]
        report[label] = dict(n=len(se),sigma=float(mad(diff)/np.sqrt(6)),
                             standardized_mad=mad(diff/se),standardized_std=float(np.std(diff/se)))
    return report


def sampled(z):
    # Recreate the stratification independently of the engine, with
    # numpy difference arrays instead of accesses to each neighbor.
    h,w = z.shape
    area = (h-2)*(w-2)
    n = min(area,32768)
    stream = np.empty(n,dtype='i8')
    state = 9173
    for j in range(n):
        state = (state*48271)%2147483647
        stream[j] = state
    cuts = np.arange(n+1)*area//n
    index = cuts[:-1]+stream%np.diff(cuts)
    a = z.astype('f8')
    dx = np.diff(a[1:-1],n=2,axis=1).ravel()[index]
    dy = np.diff(a[:,1:-1],n=2,axis=0).ravel()[index]
    return float(mad(np.r_[dx,dy])/np.sqrt(6)),len(dx)+len(dy)


def noise(z,err,dq,text):
    rows = list(csv.DictReader(io.StringIO(text)))
    assert len(rows)==1 and rows[0]['frame']==rows[0]['plane']=='1'
    reported = float(rows[0]['sigma'])
    independent,count = sampled(z)
    assert count==int(rows[0]['samples'])
    return dict(reported=reported,independent=independent,count=count,
                agrees=abs(independent-reported)<=1.e-12,global_field=axes(z,err,dq),
                quadrants=[axes(z[s],err[s],dq[s]) for s in quadrants(z)])


def profile(z,x,y):
    # Feder reference procedure, including the smaller window at an edge.
    h,w = z.shape
    r = 10 if min(x,w-1-x,y,h-1-y)>=10 else 8
    cut = z[y-r:y+r+1,x-r:x+r+1].astype('f8')
    assert cut.shape==(2*r+1,2*r+1)
    v,u = np.mgrid[-r:r+1,-r:r+1]
    sky = np.median(cut)
    def residual(p):
        dx,dy,sigma,amplitude,offset = p
        r2 = (u-dx)**2+(v-dy)**2
        return (offset+amplitude*np.exp(-r2/(2*sigma**2))-cut).ravel()
    peak = cut[r,r]-sky
    if peak<=0:
        return None
    fit = least_squares(residual,[0.,0.,2.4,peak,sky],
                        bounds=([-1.,-1.,.3,0.,-np.inf],[1.,1.,7.,np.inf,np.inf]))
    if not fit.success or not np.isfinite(fit.x).all():
        return None
    return dict(fitted=float(fit.x[2]*2.354820045),at_limit=bool(fit.active_mask.any()),
                local_rms=float(np.mean(fit.fun**2)**.5),offset=fit.x[:2].tolist())


def profiles(z,dq,text):
    h,w = z.shape
    rows = list(csv.DictReader(io.StringIO(text)))
    result = []
    for row in rows:
        x,y = int(row['x']),int(row['y'])
        assert float(row['peak'])==float(z[y,x]) or np.float32(row['peak'])==z[y,x]
        v = profile(z,x,y)
        result.append(dict(x=x,y=y,peak=float(z[y,x]),reported=float(row['fwhm_px']),
                           flagged=bool(dq[y,x]),quadrant=2*(y>=h//2)+(x>=w//2),reference=v))
    valid = [p for p in result if p['reference'] is not None]
    report = dict(accepted=len(rows),failed=len(rows)-len(valid),positions=result)
    if len(valid)>=3:
        values = np.array([p['reported'] for p in valid])
        independent = np.array([p['reference']['fitted'] for p in valid])
        pos = np.array([[1.,p['x']/(w-1)-.5,p['y']/(h-1)-.5] for p in valid])
        region = np.array([p['quadrant'] for p in valid])
        trend,_,rank,_ = np.linalg.lstsq(pos,independent,rcond=None)
        report.update(median=float(np.median(values)),reference_median=float(np.median(independent)),
                      worst=float(np.max(np.abs(values-independent))),rank=int(rank),plane=trend.tolist(),
                      scatter=mad(independent-pos@trend),range=np.percentile(independent,[0,25,75,100]).tolist(),
                      limited=sum(p['reference']['at_limit'] for p in valid),
                      quadrants=[dict(n=int((region==i).sum()),
                                      median=float(np.median(independent[region==i])) if i in region else None)
                                 for i in range(4)])
        for p,delta in zip(valid,independent-pos@trend,strict=True):
            p['field_residual'] = float(delta)
    return report
