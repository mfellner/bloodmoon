"""Independent field measurements on float32 output, in detector units.

All coordinates are zero-based FITS array indices. Neither this module nor
the separately fitted positions supply registration shifts to a product.
"""
from functools import lru_cache

from astropy.io import fits
import numpy as np

from apophis_means import reference,ulps
from apophis_positions import fit_peak,stats


def scatter(v):
    return float(1.4826*np.median(np.abs(v-np.median(v))))


@lru_cache(maxsize=256)
def aperture(x=0.,y=0.):
    # Centred on the nearest pixel with 8 by 8 fractional boundary samples.
    v,u=np.mgrid[-19:20,-19:20]
    r2=(u-x)**2+(v-y)**2
    offsets=(np.arange(8)+.5)/8-.5
    mask=sum(((u-x+i)**2+(v-y+j)**2<=81).astype(float) for i in offsets for j in offsets)/64
    return mask,(r2>=13**2)&(r2<=18**2)


def flux(z,center):
    x,y=center
    i,j=map(round,center)
    section=z[j-19:j+20,i-19:i+20].astype(float)
    assert section.shape==(39,39) and np.isfinite(section).all()
    mask,ring=aperture(x-i,y-j)
    background=np.median(section[ring])
    return float(np.sum(mask*(section-background)))


def sky_grid(z,center):
    # Same lattice for every arm, no per-result cherry-picking. MAD is
    # robust to isolated sources. Confusion and structure can still raise it.
    h,w=z.shape
    x,y=center
    mask,ring=aperture()
    samples=[]
    for j in range(128,h-128,64):
        for i in range(128,w-128,64):
            if (i-x)**2+(j-y)**2<64**2:continue
            chunk=z[j-19:j+20,i-19:i+20].astype(float)
            sky=np.median(chunk[ring])
            samples.append((float(np.sum(mask*(chunk-sky))),float(sky),scatter(chunk)))
    a=np.asarray(samples,dtype=float)
    assert len(a)>=100 and np.isfinite(a).all()
    return a


def distribution(a):
    return dict(n=len(a),median=float(np.median(a)),p05=float(np.percentile(a,5)),
                p95=float(np.percentile(a,95)))


def profile(z,first):
    grid=sky_grid(z,first)
    noise=scatter(grid[:,0])
    sigma=float(np.median(grid[:,2]))
    skylevel=distribution(grid[:,1])
    row=dict(sky=skylevel,sky_span=skylevel['p95']-skylevel['p05'],pixel_sigma=sigma,
             aperture_sigma=noise,zeros=int((z==0).sum()),negative=int((z<0).sum()),
             minimum=float(z.min()),maximum=float(z.max()),median=float(np.median(z)))
    if sigma<=0 or noise<=0:
        row['refused']='no sky variance'
        return row
    # Constant variance is used to locate the stacked peak only. Do not
    # report this fit's formal significance as an independent SNR.
    v=np.broadcast_to(sigma,z.shape)
    fit=fit_peak(z,v,np.broadcast_to(0,z.shape),first,np.inf)
    if isinstance(fit,str):
        row['refused']=fit
        return row
    xy=[float(fit[k]) for k in ('x','y')]
    value=flux(z,xy)
    row.update(xy=xy,fwhm=float(fit['width']),flux=value,snr=value/noise,
               center_error=float(np.linalg.norm(xy-np.asarray(first))))
    # Fixed-seed, matching draws for each result. Conditional on the
    # measured target, indicative of uncertainty from the background only.
    rng=np.random.default_rng(128669)
    chosen=rng.integers(len(grid),size=(512,len(grid)))
    samples=grid[chosen,0]
    spread=1.4826*np.median(np.abs(samples-np.median(samples,axis=1)[:,None]),axis=1)
    if spread.min()>0:row['sky_snr_bootstrap']=distribution(value/spread)
    return row


def position_errors(xy,pos):
    assert xy.shape==pos.shape and np.isfinite(xy).all()
    difference=xy-pos
    applied=difference-difference[0]
    absolute=np.linalg.norm(difference,axis=1)
    radial=np.linalg.norm(applied,axis=1)
    result=dict(centroid=stats(absolute[1:-1]),displacement=stats(radial[1:-1]),
                endpoint_error=float(radial[-1]),mean_error=list(applied[1:-1].mean(axis=0)),
                over_half=[i+1 for i,e in enumerate(radial) if e>.5],
                identity_review=[i+1 for i,e in enumerate(absolute) if e>1.5])
    result['passed']=bool(result['displacement']['rms']<=.5 and not result['identity_review'])
    return result


def unstacked(paths,pos):
    samples=np.array([flux(fits.getdata(p),xy) for p,xy in zip(paths,pos,strict=True)])
    return dict(mean=float(samples.mean()),sample_se=float(samples.std(ddof=1)/np.sqrt(len(samples))),
                distribution=distribution(samples))


def signed_mean(paths,offsets,out,scale=1.):
    expected,count=reference(paths,offsets)
    actual=out.astype(float)*scale
    error=np.abs(actual-expected)
    q=ulps(expected,actual)
    # Separate coverage from field values for partial edge pixels.
    full=count==len(paths)
    assert full.any() and np.isfinite(error).all()
    n=int(full.sum())
    return dict(coverage=[int(count.min()),int(count.max())],complete=n,
                complete_fraction=n/count.size,partial=count.size-n,
                max_ulp=int(q.max()),over_one=int((q>1).sum()),exact=int((q==0).sum()),
                max_error=float(error.max()),full_max=float(error[full].max()),
                full_p95=float(np.percentile(error[full],95)),full_median=float(np.median(error[full])),
                expected_negative=int((expected<0).sum()),
                lost_negative=int(((expected<0)&(actual>=0)).sum()))


def relative(row,ideal):
    if 'refused' in row or 'refused' in ideal or ideal['flux']<=0:return None
    return {k:float(row[k]/ideal[k]-1.) for k in ['flux','fwhm','snr','pixel_sigma','sky_span'] if ideal[k]>0}
