"""Diagnostic only. A raw intensity check cannot replace a failed WCS comparison."""
import argparse
from pathlib import Path
import json

import numpy as np
from astropy.io import fits
from scipy.ndimage import maximum_filter
from scipy.optimize import least_squares

from tess_solve import CHECK,inside,projection,sha
from tess import science


def profile(data,x,y):
    # A bounded, independent source measurement with a local pedestal.
    cut=data[y-4:y+5,x-4:x+5].astype('f8')
    v,u=np.mgrid[-4:5,-4:5]
    edge=np.maximum(abs(u),abs(v))==4
    sky=np.median(cut[edge])
    peak=cut[4,4]-sky
    if not np.isfinite(peak) or peak<=0:return None
    z=(cut-sky)/peak
    if np.median(abs(z[edge]))>.1:return None
    def error(theta):
        x0,y0,wx,wy,height,b=theta
        g=height*np.exp(-0.5*(((u-x0)/wx)**2+((v-y0)/wy)**2))
        return (b+g-z).ravel()
    fit=least_squares(error,[0,0,1,1,1,0],loss='soft_l1',f_scale=.025,
                      bounds=([-1,-1,.35,.35,.5,-.4],[1,1,3,3,2.5,.4]))
    if not fit.success or np.sqrt(np.mean(fit.fun**2))>.08:return None
    return np.array([x,y])+fit.x[:2]


def compare(table,w,solved,data):
    ids,org=inside(w,table[:,1:3])
    predicted=solved.all_world2pix(table[ids,1:3],0,tolerance=1e-8)
    peaks=np.column_stack(np.where((maximum_filter(data,size=7)==data)&(data>np.median(data))))[:,::-1]
    measured=[]
    for i,(p,q) in enumerate(zip(org,predicted,strict=True)):
        # Both maps get the same radius. Discard ambiguity rather than
        # choose whichever source agrees better with one of the maps.
        nearby=peaks[np.minimum(np.linalg.norm(peaks-p,axis=1),np.linalg.norm(peaks-q,axis=1))<=3.]
        if len(nearby)!=1:continue
        x,y=nearby[0]
        if min(x,y)<4 or max(x,y)>=2044:continue
        if data[y,x]>90000:continue
        pt=profile(data,x,y)
        if pt is None:continue
        measured.append([np.linalg.norm(pt-p),np.linalg.norm(pt-q),np.linalg.norm(q-p)])
    arr=np.array(measured)
    assert len(arr)>=8
    return len(org),len(arr),np.sqrt(np.mean(arr**2,axis=0)),arr.max(0)


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for name in ('catalog','raw','solved'):arg.add_argument(name,type=Path)
    a=arg.parse_args()
    assert sha(a.catalog)==CHECK
    table=np.loadtxt(a.catalog,delimiter=',',skiprows=1)
    report=json.loads((a.solved/'results.json').read_text())
    for item in report['fields']:
        if item['exit']:continue
        filename=a.solved/item['file']
        assert sha(filename)==item['sha256']
        with fits.open(a.raw/item['archive']) as f:
            w=projection(f[1].header)
            image=f[1].data[science(f[1].header)]
            m=projection(fits.getheader(filename))
            n,count,rms,worst=compare(table,w,m,image)
            print(item['file'],count,'of',n,'RMS archive, solved, difference',rms.round(5),
                  'max',worst.round(4),flush=True)


if __name__=='__main__':main()
