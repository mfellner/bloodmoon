"""Cross-midnight V subframes, incompatible flats and an independent dark mean."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import warnings

from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np

from lco import measure, obtain, sha256, source, verify_sources
from teide import METHODS, ROOT, select

MANIFEST = ROOT/'tracking/ls-her.json'
SHAPE = 2400, 2400


def controls(cli, raw, path, rows):
    lights = [source(raw,r) for r in rows if r['split']=='development'][:2]
    counts = Counter()
    dest = path/'unexpected.fit'
    for r in rows:
        if r['split']!='control':
            continue
        p = subprocess.run([cli,'calibrate','LL'+r['role'],'mean',dest,METHODS,*lights,source(raw,r)],
                           cwd=path,capture_output=True,timeout=60)
        assert p.returncode==1 and not dest.exists() and b'dimensions' in p.stderr, r['id']
        counts[r['role']] += 1
    assert counts=={'F':10,'B':30,'D':10}
    print('Incompatible readouts rejected',dict(counts))


def check_decode(cli, raw, path, group):
    copies = path/'unpacked'
    copies.mkdir()
    files = [source(raw,r) for r in group]
    measure(cli,path,'decode',['batch',copies,'{name}.fits','--',*files])
    samples = {'D':[], 'L':[]}
    high, points, error = Counter(), 0, 0.
    axis = np.linspace(0,2399,9)
    xy = np.column_stack([v.ravel() for v in np.meshgrid(axis,axis)])
    for r, f in zip(group,files):
        raw_pixels, h = fits.getdata(f,header=True)
        other, t = fits.getdata(copies/f"{r['id']}.fits",header=True,memmap=True)
        assert other.shape==SHAPE and np.array_equal(other,raw_pixels), r['id']
        assert t['CCDSUM']=='1 1' and t['CCDSEC']=='[1:9600,1:6422]'
        for key in ('DATE-OBS','EXPTIME','INSTRUME','GAIN','CCDSTEMP','FILTER','OBSTYPE','TRIMSEC'):
            assert h[key]==t[key], (r['id'],key)
        if r['role']=='L':
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',FITSFixedWarning)
                a,b = WCS(h).celestial,WCS(t).celestial
            assert a.has_celestial and b.has_celestial
            drift = np.max(np.abs(xy-b.all_world2pix(a.all_pix2world(xy,0),0)))
            assert drift<=1e-6
            error=max(error,float(drift))
            points+=len(xy)
        if r['role'] in samples:
            samples[r['role']].append(raw_pixels)
        high[r['role']] += int((other>=60000).sum())
        del other
    print('Exact decode',len(files)*2400**2,'at or above 60000',dict(high),'WCS points',points,'worst inverse pixels',error)
    return samples


def compare(samples, result):
    image,h = fits.getdata(result,header=True)
    assert image.shape==SHAPE and h['CCDSUM']=='1 1' and h['CCDSEC']=='[1:9600,1:6422]'
    assert 'DATE-OBS' not in h
    different,worst = 0,0.
    for y in range(0,2400,64):
        rows=slice(y,min(2400,y+64))
        dark=np.median(np.stack([a[rows] for a in samples['D']]),axis=0)
        expected=(np.mean(np.stack([a[rows] for a in samples['L']]),axis=0,dtype='f8')-dark).astype('f4')
        actual=image[rows]
        assert np.isfinite(actual).all()
        difference=np.abs(actual-expected)
        assert np.all(difference <= np.abs(np.nextafter(expected,actual.astype('f4'))-expected))
        different += int((difference!=0).sum())
        worst=max(worst,float(difference.max()))
    center=np.median(image)
    sigma=1.4826*np.median(np.abs(image-center))
    print('Dark only',image.size,'negative',int((image<0).sum()),'above 6 sigma',int((np.abs(image-center)>6*sigma).sum()),
          'at or above 60000',int((image>=60000).sum()),'differences',different,'worst',worst,'sha256',sha256(result))


def run(cli, raw, path, rows, split):
    group=select(rows,split)
    roles=''.join(r['role'] for r in group)
    assert Counter(roles)=={'L':8 if split=='combined' else 4,'D':10,'B':34}
    assert {r['time'][:10] for r in group if r['role']=='L'}=={'2026-04-20','2026-04-21'}
    print(split,dict(Counter(roles)),sha256(cli))
    path.mkdir()
    if split=='development':
        controls(cli,raw,path,rows)
    samples=check_decode(cli,raw,path,group)
    files=[source(raw,r) for r in group]
    target=path/'mean.fit'
    options=[METHODS,'--checkpoint=night.bmresume',*files]
    measure(cli,path,'mean',['calibrate',roles,'mean',target,*options])
    compare(samples,target)
    measure(cli,path,'reopen',['info',target])
    measure(cli,path,'resume',['calibrate',roles,'mean','replay.fit',*options])
    assert sha256(target)==sha256(path/'replay.fit')
    # A same-exposure dark carries the bias. No flat is eligible here.
    measure(cli,path,'no-bias',['calibrate',roles.replace('B',''),'mean','dark.fit',METHODS,
                               *[f for f,k in zip(files,roles) if k!='B']])
    assert np.array_equal(fits.getdata(target),fits.getdata(path/'dark.fit'))


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('raw',type=Path)
    arg.add_argument('output',type=Path)
    arg.add_argument('--split',choices=['development','validation','combined'],required=True)
    arg.add_argument('--fetch',action='store_true')
    a=arg.parse_args()
    assert sha256(MANIFEST)=='787f26b70e02984597027be80bb3684977c8bd0cc577c495d9a5514f30fceff9'
    rows=json.loads(MANIFEST.read_text())
    if a.fetch:
        plan=json.loads((ROOT/'tracking/ls-her-plan.json').read_text())
        names={r['id']:r['filename'] for r in plan}
        a.raw.mkdir(exist_ok=True)
        for r in rows:
            obtain(a.raw,dict(r,filename=names[r['id']]))
    verify_sources(a.raw,rows)
    try:
        run(a.cli.resolve(),a.raw.resolve(),a.output.resolve(),rows,a.split)
    finally:
        verify_sources(a.raw,rows)


if __name__=='__main__':
    main()
