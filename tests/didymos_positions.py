"""Identify the complete PDS series independently of either tracker."""
import argparse
import hashlib
import json
from pathlib import Path
import warnings

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS, FITSFixedWarning
import numpy as np

from apophis_positions import assess, controls, fit_peak, self_test, stats, summary, to_pixel
from didymos_files import digest, filename, plan, sources, validate
from didymos_sky import TRACK, reference
from sinistro_positions import epoch


def uncertainties(z,h):
    gain,rn=h['GAIN'],h['RDNOISE']
    threshold=min(h['SATURATE'],h['MAXLIN'])
    if gain!=1. or not 0<rn<100 or not 0<threshold<1.e7:
        raise ValueError('Detector noise or limit unavailable')
    mask=(z>=threshold)|~np.isfinite(z)
    # Counts already include the sky. No BPM or ERR plane is supplied.
    error=np.sqrt(np.maximum(z,0)/gain+(rn/gain)**2)
    return error,mask,threshold


def measure(number, h, z, sky, i, first):
    stars,isolated,times,predictions=sky
    mid=times[i]
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',FITSFixedWarning)
        w=WCS(h)
    assert w.has_celestial and abs(np.sqrt(abs(np.linalg.det(w.pixel_scale_matrix)))*3600-.389)<.01
    if first is None:
        first=w
    topo=predictions['mpc'][i]
    u,v=topo[1:3]
    xy=to_pixel(w,u,v)
    assert np.isfinite(xy).all()
    err,mask,limit=uncertainties(z,h)
    field=controls(stars[isolated],mid,w,xy,z,err,mask,limit)
    target=fit_peak(z,err,mask,xy,limit,True)
    if isinstance(target,dict):
        target['distance']=float(np.hypot(target['dx'],target['dy']))
    ra,dec=epoch(stars,mid)
    nearest=np.min(np.linalg.norm(to_pixel(w,ra,dec).T-xy,axis=1))
    alt={name:to_pixel(w,*predictions[name][i,1:3])-xy for name in ('mjd','header')}
    geo=predictions['geo'][i,1:3]
    parallax=SkyCoord(u,v,unit='deg').separation(SkyCoord(*geo,unit='deg')).arcsec
    record=dict(id=number,seconds=float((mid-times[0]).sec),predicted=list(xy),
                in_first=list(to_pixel(first,u,v)),parallax=float(parallax),scale=.389,
                rate=list(topo[3:5]),three_sigma=list(topo[6:]),nearest=float(nearest),
                alternatives={name:list(d) for name,d in alt.items()},
                controls=field,target=target)
    return record,first


def run(cache,band,receipt,first_only):
    records=json.loads(receipt.read_bytes())
    if first_only:
        assert band=='w' and len(records)==1 and records[0]['number']==146
        paths=[cache/'w'/filename(146)]
        assert validate(paths[0],plan(band)[0],json.loads((cache/'raw-146.json').read_bytes()))==records[0]
    else:
        paths=sources(cache,band,receipt)
    sky,identity=reference(cache,band)
    lock=(TRACK/'didymos-sky.json').read_bytes()
    assert hashlib.sha256(lock).hexdigest()=='02dd3de8ecf5c207be6d338cb4fcf3e929a86ded0e033ca15b6efca8b487073c'
    assert identity in json.loads(lock)
    report=dict(band=band,receipt=digest(receipt),local=identity['ephemeris']['mpc'],
                geocenter=identity['ephemeris']['geo'],frames=[],failures=[])
    first=None
    for i,(r,p) in enumerate(zip(records,paths,strict=True)):
        with fits.open(p,memmap=True) as f:
            item,first=measure(r['number'],f[0].header,f[0].data,sky,i,first)
        issues=assess(item)
        report['frames'].append(item)
        report['failures'].extend(issues)
        print(r['number'],item['controls']['count'],[k for _,k in issues],flush=True)
    stats_out=summary(report)
    for name in ('mjd','header'):
        delta=np.array([r['alternatives'][name] for r in report['frames']])
        for kind,offset in [('absolute',delta),('relative',delta-delta[0])]:
            stats_out[f'{name}_{kind}']=stats(np.linalg.norm(offset,axis=1))
    report['summary']=stats_out
    for r,p in zip(records,paths,strict=True):
        assert digest(p)==r['sha256']
    return report


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cache',type=Path)
    arg.add_argument('band',choices=['w','rp'])
    arg.add_argument('receipt',type=Path)
    arg.add_argument('output',type=Path)
    arg.add_argument('--first',action='store_true')
    a=arg.parse_args()
    self_test()
    result=run(a.cache,a.band,a.receipt,a.first)
    with a.output.open('x') as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write('\n')
    assert not result['failures'], len(result['failures'])
