"""Evaluate the frozen B and V standard-star lists independently.

Use --baseline for the original 8-pixel estimator. If the original is
rejected, also run against a separate Astropy extraction for diagnosis.
A diagnostic pass never replaces a failed original.
"""
import argparse
import csv
import json
from pathlib import Path
import re
import subprocess
import tempfile
import time
import warnings

from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
import numpy as np

from standards import catalog,selection,sha,TRACK,write


def run(cli,source,table,csv_path,radius):
    start=time.monotonic()
    p=subprocess.run(['/usr/bin/time','-lp',cli,'catalog',source,table,str(radius)],
                     cwd=csv_path.parent,timeout=120,capture_output=True)
    wall=time.monotonic()-start
    peak=int(re.search(rb'(\d+)\s+maximum resident',p.stderr)[1])
    record=dict(exit=p.returncode,wall_s=round(wall,4),rss=peak)
    if p.returncode:
        assert p.returncode==1 and not p.stdout
        print(csv_path.stem,'refusal',p.stderr.splitlines()[0][:130],flush=True)
        return record,[]
    with csv_path.open('xb') as f:f.write(p.stdout)
    record['sha256']=sha(csv_path)
    return record,list(csv.DictReader(p.stdout.decode().splitlines()))


def summary(d,color,pix,uncertainty):
    d=np.asarray(d)
    m=np.mean(d)
    slopes=[]
    for a in [color,pix[:,0]/1000,pix[:,1]/1000]:
        centered=a-np.mean(a)
        slopes.append(float(np.dot(d-m,centered)/np.dot(centered,centered)) if np.ptp(a)>0 else None)
    return dict(n=len(d),bias=float(m),rms=float(np.mean(d*d)**.5),maximum=float(np.max(abs(d))),
                scatter=float(np.std(d,ddof=1)),reference_rms=float(np.mean(uncertainty**2)**.5),
                slope_color=slopes[0],slope_x_kpx=slopes[1],slope_y_kpx=slopes[2])


def oracle(f,pts,stars,r):
    # Independent NumPy aperture and local sky mean. No clipping, no
    # masking, no access to the instrument's precomputed catalog.
    yy,xx=np.mgrid[-2*r:2*r+1,-2*r:2*r+1]
    d2=xx**2+yy**2
    core=d2<=r*r
    outer=(d2>=2.25*r*r)&(d2<=4*r*r)
    out=[]
    for (a,b),star in zip(pts,stars,strict=True):
        x,y=np.floor([a+.5,b+.5]).astype(int)
        assert min(x,y)>=r*2 and max(x,y)+r*2<4096
        region=np.s_[y-r*2:y+r*2+1,x-r*2:x+r*2+1]
        stamp=f['SCI'].data[region].astype('f8')
        mask=f['BPM'].data[region]!=0
        sigma=f['ERR'].data[region].astype('f8')
        flux=np.sum(stamp[core]-np.mean(stamp[outer]))
        variance=np.sum(sigma[core]**2)+(core.sum()/outer.sum())**2*np.sum(sigma[outer]**2)
        out.append(dict(id=star['id'],x=float(a),y=float(b),check=star['check'],
                        aperture_mask=int(mask[core].sum()),sky_mask=int(mask[outer].sum()),
                        saturation=bool(np.any(stamp[core]>=f['SCI'].header['SATURATE'])),
                        flux=float(flux),err_plane=float(variance**.5)))
    return out


def evaluate(cli,raw,record,stars,field,band,out,baseline,radius):
    assert sha(raw)==record['sha256']
    label=f'{field}-{band}'
    table=out/(label+'.csv')
    with table.open('x') as file:
        file.write('id,ra,dec,known_mag\n')
        for s in stars:
            mag='?' if s['check'] else str(s[band])
            file.write(f"S{s['id']},{s['ra']},{s['dec']},{mag}\n")
    attempt,rows=run(cli,raw,table,out/(label+'-original.csv'),radius)
    result=dict(original=attempt)
    with fits.open(raw) as f:
        h=f['SCI'].header
        assert h['OBJECT']==field and h['FILTER']==band and h['WCSERR']==0
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',FITSFixedWarning)
            w=WCS(h)
        pts=w.all_world2pix([[s['ra'],s['dec']] for s in stars],0)
        ref=oracle(f,pts,stars,radius)
        result['apertures']=ref
        print(label,'flagged aperture / sky / saturated / nonpositive',
              sum(bool(i['aperture_mask']) for i in ref),sum(bool(i['sky_mask']) for i in ref),
              sum(i['saturation'] for i in ref),sum(i['flux']<=0 for i in ref),flush=True)
        if baseline and not rows:
            with tempfile.TemporaryDirectory() as work:
                tmp=Path(work)/'separate.fits'
                fits.PrimaryHDU(f['SCI'].data,header=h.copy()).writeto(tmp)
                np.testing.assert_array_equal(fits.getdata(tmp),f['SCI'].data)
                result['diagnostic'],rows=run(cli,tmp,table,out/(label+'-diagnostic.csv'),radius)
    assert sha(raw)==record['sha256']
    checks=np.array([s['check'] for s in stars])
    mags=np.array([s[band] for s in stars])
    flux=np.array([r['flux'] for r in ref])
    if not rows:return result,None,pts[checks]
    assert [r['id'] for r in rows]==['S'+str(s['id']) for s in stars]
    if baseline:
        np.testing.assert_allclose(np.array([[float(r['x']),float(r['y'])] for r in rows]),pts,rtol=0,atol=1e-6)
        np.testing.assert_allclose([float(r['flux']) for r in rows],flux,rtol=1e-11,atol=1e-7)
        inst=-2.5*np.log10(flux)
        predicted=inst+np.median((mags-inst)[~checks])
        np.testing.assert_allclose([float(r['mag']) for r in rows],predicted,rtol=0,atol=1e-8)
    assert all(not r['residual'] for r,s in zip(rows,stars,strict=True) if s['check'])
    residual=np.array([float(r['mag']) for r,s in zip(rows,stars,strict=True) if s['check']])-mags[checks]
    return result,residual,pts[checks]


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for name in ['cli','raw','output']:arg.add_argument(name,type=Path)
    arg.add_argument('--split',choices=['development','validation'],default='development')
    arg.add_argument('--baseline',action='store_true')
    a=arg.parse_args()
    cli,raw,out=a.cli.resolve(),a.raw.resolve(),a.output.resolve()
    out.mkdir()
    fields=selection(a.split)
    stars=catalog(raw,False,fields)
    rows=json.loads((TRACK/f'standards-{a.split}.json').read_bytes())
    receipts={r['id']:r for r in rows}
    data=dict(cli=sha(cli),baseline=a.baseline,split=a.split,fields={})
    failed=[]
    for key,info in fields.items():
        band_results={}
        errors={}
        coords={}
        blind=[s for s in stars[key] if s['check']]
        color=np.array([s['B']-s['V'] for s in blind])
        sigma={band:np.array([s['e_'+band] for s in blind]) for band in 'BV'}
        for row in info['frames']:
            band=row['FILTER']
            record=receipts.pop(row['id'])
            report,delta,pts=evaluate(cli,raw/row['filename'],record,stars[key],key,band,out,a.baseline,8)
            band_results[band]=report
            coords[band]=pts
            if report['original']['exit']:failed.append((key,band,'original'))
            if delta is not None:
                assert len(delta)==len(blind) and np.isfinite(delta).all()
                errors[band]=delta
        if len(errors)==2:
            errors['B-V']=errors['B']-errors['V']
            sigma['B-V']=np.hypot(sigma['B'],sigma['V'])
            band_results['B-V']={}
            coords['B-V']=coords['V']
        for band in ('B','V','B-V'):
            if band not in errors:
                failed.append((key,band,'missing'))
                continue
            metrics=summary(errors[band],color,coords[band],sigma[band])
            if metrics['rms']>.05:failed.append((key,band,'rms'))
            print(key,band,len(blind),'RMS, bias, worst',
                  *[round(metrics[k],6) for k in ('rms','bias','maximum')],flush=True)
            band_results[band]['metrics']=metrics
            band_results[band]['deltas']=errors[band].tolist()
        data['fields'][key]=band_results
    assert not receipts and sha(cli)==data['cli']
    data['failures']=failed
    write(out,'results',data)
    assert not failed,failed


if __name__=='__main__':main()
