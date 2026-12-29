"""Analytic star and covariance controls. No HST data required."""
from pathlib import Path
import argparse
import json

import numpy as np
from scipy import ndimage, special
from scipy.stats import qmc
import sampling_controls as kernels

WIDTHS=(.6,.9,1.3,1.8)


def phases():
    # Cover both source phases and the reference sampling independently.
    values=qmc.Sobol(d=4,seed=42,scramble=True).random_base2(9)
    values=np.vstack((values,[[.5,.5,.5,.5],[.5,.5,0,0],[0,0,.5,.5],[0,.5,.5,0]]))
    return values[:,:2]-.5,values[:,2:]


def basis(method,translations,axis):
    # Rows are output centers. Columns are input centers.
    r=kernels.TAPS[method]
    weights=kernels.weights(translations[:,axis],method)
    matrix=np.zeros((len(weights),25,37))
    for j in range(25):
        matrix[:,j,7-r+j:7+r+j]=weights
    return matrix


def star(axis,centers,sigma):
    def integral(delta):
        return special.ndtr((axis[None,:]+delta-centers[:,:,None])/sigma)
    a=integral(.5)-integral(-.5)
    return a[:,1,:,None]*a[:,0,None,:]


def power(operator,sigma):
    if sigma:
        operator=ndimage.gaussian_filter(operator,(0,sigma,sigma),mode='constant')
    return np.square(operator).sum(axis=(1,2))


def trial(method):
    center,shift=phases()
    x=basis(method,shift,0)
    y=basis(method,shift,1)
    source=np.arange(-18,19)
    axis=np.arange(-12,13)
    dx=axis[None,None,:]-center[:,0,None,None]
    dy=axis[None,:,None]-center[:,1,None,None]
    aperture=(dx*dx+dy*dy<=9).astype(float)
    # Independent reference and source noise. Propagate aperture back
    # through the transpose, then convolve with the noise correlation filter.
    transpose=y.transpose(0,2,1)@aperture@x
    result={}
    for corr in (0,.7):
        a,b=power(aperture,corr),power(transpose,corr)
        result[str(corr)]=float(np.median((a+b)/(2*a)))
    for sigma in WIDTHS:
        ref=star(axis,center,sigma)
        shifted=star(source,center+shift,sigma)
        sky=-.125
        moved=y@(shifted+sky)@x.transpose(0,2,1)
        stack=(ref+moved-sky)*.5
        # The adjoint must give exactly the same aperture measurement.
        def total(a):
            return a.sum(axis=(1,2))
        np.testing.assert_allclose(total(stack*aperture),.5*(total(ref*aperture)+
                                   total(shifted*transpose)),rtol=0,atol=1e-14)
        flux=total(stack)
        error=np.hypot(total(stack*dx),total(stack*dy))/flux
        below=-stack.min(axis=(1,2))/ref.max(axis=(1,2))
        bias=total(stack*aperture)/total(ref*aperture)-1
        result[str(sigma)]=dict(total_flux_error=float(np.max(np.abs(flux-1))),
                                centroid=float(error.max()),undershoot=float(below.max()),
                                aperture_bias=float(np.median(bias)),
                                aperture_p95_abs=float(np.percentile(np.abs(bias),95)))
    return result


def gates(measures):
    reference=measures['compact']
    for name,row in measures.items():
        failures=[]
        for key in ('0','0.7'):
            if row[key]>reference[key]+1e-12:
                failures.append('variance '+key)
        for width in WIDTHS:
            item=row[str(width)]
            for key,limit in [('total_flux_error',1e-5),('centroid',.05),
                              ('undershoot',.02),('aperture_bias',.01)]:
                if abs(item[key])>limit:failures.append((width,key))
        row['failures']=failures
        print(name,round(row['0'],6),round(row['0.7'],6),failures,flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--family',choices=['initial','refined'])
    args=parser.parse_args()
    if args.family:
        kernels.add_bands(kernels.candidates(args.family))
    kernels.invariants()
    measurements={k:trial(k) for k in kernels.LOCAL}
    gates(measurements)
    with args.out.open('x') as out:
        json.dump(dict(family=args.family,metrics=measurements),out,indent=2)


if __name__=='__main__':
    main()
