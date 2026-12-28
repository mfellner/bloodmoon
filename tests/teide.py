"""Audit the Tenerife field split with independent header, pixel and WCS checks."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import warnings

from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np

from lco import measure, obtain, reduced_files, sha256, source, verify_sources

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT/'tracking/tenerife.json'
SHAPE = 6388, 9576
METHODS = '--masters=median:median:median:night'


def select(rows, split, band=None):
    return [r for r in rows if r['split'] != 'control'
            and (r['role'] != 'L' or split == 'combined' or r['split'] == split)
            and (not band or r['role'] in 'BD' or r['band'] == band)]


def controls(cli, path, raw, rows):
    pairs = {k: [source(raw,r) for r in rows if r['split']=='development' and r['band']==k][:2]
             for k in ('B','V','rp')}
    count = 0
    for r in rows:
        if r['split'] != 'control':
            continue
        band = r['band'] if r['role']=='F' else 'B'
        dest = path/'unexpected.fit'
        out = subprocess.run([cli,'calibrate','LL'+r['role'],'mean',dest,METHODS,
                              *pairs[band],source(raw,r)], capture_output=True, timeout=30)
        assert out.returncode == 1 and not dest.exists(), r['id']
        assert b'dimensions' in out.stderr, (r['id'],out.stderr[:120])
        count += 1
    assert count == 59
    print('Wrong readout rejected', count)


def trim(cli, path, raw, selected, split):
    crops = path/'trim'
    crops.mkdir(exist_ok=True)
    needed = [row for row, name in zip(selected, reduced_files(path,selected)) if not name.exists()]
    if not needed:
        return
    if shutil.disk_usage(path).free < 20*2**30 + len(needed)*245000000:
        raise RuntimeError('Insufficient storage for crops and working space')
    sources = [source(raw,r) for r in needed]
    measure(cli,path,'trim-'+split,['batch','trim','{name}.fits','trimsec','--',*sources])
    print('New trims', len(needed), 'bytes', sum(x.stat().st_size for x in reduced_files(path,needed)))


def check_crops(path, raw, rows):
    counts, bright = Counter(), Counter()
    error, points = 0., 0
    grid = np.meshgrid(np.linspace(0,9575,9), np.linspace(0,6387,9))
    xy = np.column_stack([a.ravel() for a in grid])
    for r, f in zip(rows,reduced_files(path,rows)):
        original, h = fits.getdata(source(raw,r), header=True)
        a, t = fits.getdata(f, header=True, memmap=True)
        assert a.shape == SHAPE and original.shape == (6422,9600)
        assert t['BMGRID'] == '9600,6422,0,0,1,2' and t['BMCCDSEC'] == '[1:9600,1:6422]'
        assert 'TRIMSEC' not in t and 'CCDSEC' not in t
        for key in ('DATE-OBS','EXPTIME','INSTRUME','GAIN','CCDSTEMP','FILTER','CCDSUM','OBSTYPE'):
            assert h[key] == t[key], (r['id'],key)
        if r['role']=='L':
            with warnings.catch_warnings():
                warnings.simplefilter('ignore', FITSFixedWarning)
                old, new = WCS(h).celestial, WCS(t).celestial
            assert old.has_celestial and new.has_celestial
            world = old.all_pix2world(xy,0)
            back = new.all_world2pix(world,0)
            diff = float(np.max(np.abs(back-xy)))
            assert diff <= 1.e-6, (r['id'],diff)
            error=max(error,diff)
            points += len(xy)
        for y in range(0,SHAPE[0],128):
            region = slice(y,min(y+128,SHAPE[0]))
            assert np.array_equal(a[region],original[region,:9576]),r['id']
            bright[r['role']] += int((a[region]>=60000).sum())
        counts[r['role']] += 1
        del original, a
    print('Exact crops',dict(counts),len(rows)*int(np.prod(SHAPE)),'samples')
    print('At or above 60000 ADU',dict(bright),'WCS points',points,'worst inverse pixels',error)


def corrected(cli, path, rows, split, band, replay):
    """Compare an unregistered detector mean. Do not mix filters."""
    group = select(rows,split,band)
    files = reduced_files(path,group)
    roles = ''.join(r['role'] for r in group)
    assert roles.count('F') == (0 if band=='V' else 5)
    assert roles.count('B') == 30 and roles.count('D') == 10
    assert roles.count('L') == (20 if split=='combined' else 10)
    dates = {r['time'][:10] for r in group if r['role']=='L'}
    assert dates == {'2026-05-12','2026-05-13'}
    folder = path/(split+'-'+band)
    folder.mkdir()
    target = folder/'master.fit'
    options = [METHODS,*files]
    if replay:
        options.insert(1,'--checkpoint=night.bmresume')
    print(split,band,'dark only' if band=='V' else 'dark and flat',dict(Counter(roles)))
    measure(cli,folder,'master',['calibrate',roles,'mean',target,*options])
    if replay:
        measure(cli,folder,'resume',['calibrate',roles,'mean','replay.fit',*options])
        assert sha256(folder/'replay.fit') == sha256(target)
    measure(cli,folder,'reopen',['info',target])
    numerical(group,files,target)


def numerical(group, files, target):
    samples = {k: [] for k in 'LBDF'}
    for r,f in zip(group,files):
        samples[r['role']].append(fits.getdata(f,memmap=True))

    def regions():
        for i in range(0,SHAPE[0],64):
            yield slice(i,min(i+64,SHAPE[0]))

    def median(role,s):
        values = np.stack([a[s] for a in samples[role]])
        return np.median(values,axis=0,overwrite_input=True).astype('f4')

    flat = np.ones(SHAPE,dtype='f4')
    if samples['F']:
        for s in regions():
            flat[s] = median('F',s)-median('B',s)
        assert np.isfinite(flat).all()
        print('Bias-corrected median flat min',flat.min(),'mean',flat.mean(dtype='f8'),
              'max',flat.max(),'nonpositive',np.count_nonzero(flat<=0))
        assert np.all(flat>0)
    mean = flat.mean(dtype='f8')
    data,h = fits.getdata(target,header=True,memmap=True)
    assert data.shape == SHAPE and h['BMGRID']=='9600,6422,0,0,1,2'
    assert h['CCDSUM']=='1 1' and h['BMCCDSEC']=='[1:9600,1:6422]'
    assert 'DATE-OBS' not in h
    # Thresholds for descriptive tails. Do not clip or remove any samples.
    subset = data.ravel()[::97].astype('f8')
    center = np.median(subset)
    spread = 1.4826*np.median(np.abs(subset-center))
    different, negatives, max_error, tails, bright = 0,0,0.,0,0
    for s in regions():
        dark = median('D',s)
        divisor = (flat[s].astype('f8')/mean).astype('f4')
        acc = np.zeros_like(dark,dtype='f8')
        for light in samples['L']:
            acc += (light[s]-dark)/divisor
        expected = (acc/len(samples['L'])).astype('f4')
        a = data[s]
        assert np.isfinite(a).all() and np.isfinite(expected).all()
        different += int(np.count_nonzero(a!=expected))
        max_error = max(max_error,float(np.max(np.abs(a-expected))))
        negatives += int(np.count_nonzero(a<0))
        bright += int(np.count_nonzero(a>=60000))
        tails += int(np.count_nonzero(np.abs(a-center)>6*spread))
        step = np.abs(np.nextafter(expected, a.astype('f4'))-expected)
        assert np.all(np.abs(a-expected)<=step)
    print('Compared',data.size,'negative',negatives,'at or above 60000',bright,
          'outside six robust sigmas',tails,'differences',different,'max absolute',max_error,
          'sha256',sha256(target))


def main():
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cli',type=Path)
    parser.add_argument('sources',type=Path)
    parser.add_argument('work',type=Path)
    parser.add_argument('--fetch',action='store_true')
    parser.add_argument('--split',choices=['development','validation','combined'],default='development')
    parser.add_argument('--prepare',action='store_true')
    parser.add_argument('--run',action='store_true')
    parser.add_argument('--checkpoint',action='store_true')
    parser.add_argument('--bands',nargs='+',choices=['B','V','rp'],default=['B','V','rp'])
    args=parser.parse_args()
    cli,raw,path = [p.resolve() for p in (args.cli,args.sources,args.work)]
    assert sha256(CATALOG)=='6d268505d69cbaa3b5ecf8c079aa55988135e1bc2eccda210f558c6cbf837ab3'
    rows=json.loads(CATALOG.read_text())
    if args.fetch:
        raw.mkdir(exist_ok=True)
        plan = json.loads((ROOT/'tracking/tenerife-plan.json').read_text())
        names = {r['id']:r['filename'] for r in plan}
        for row in rows:
            obtain(raw,dict(row,filename=names[row['id']]))
    verify_sources(raw,rows)
    path.mkdir(exist_ok=True)
    selected=select(rows,args.split)
    if args.prepare:
        controls(cli,path,raw,rows)
        trim(cli,path,raw,selected,args.split)
    check_crops(path,raw,selected)
    if args.run:
        for band in args.bands:
            corrected(cli,path,rows,args.split,band,args.checkpoint)
    verify_sources(raw,rows)


if __name__=='__main__':
    main()
