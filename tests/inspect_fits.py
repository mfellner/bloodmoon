"""Time FITS inspection on macOS and compare exact diagnostics with a prior binary."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import statistics
import struct
import subprocess
import tempfile
import time

from astropy.io import fits
import numpy as np
from lco import sha256


def manual(values, report, shape):
    """The repeated .25-ADU ramp keeps both sums exactly representable in float64."""
    first, summary = report.decode().splitlines()
    assert first == f'{shape[1]} x {shape[0]} x 1'
    tokens = summary.replace('~', '').split()
    assert tokens[::2] == ['plane','min','max','mean','median','sigma']
    _, low, high, mean, median, sigma = map(float,tokens[1::2])
    lo, hi = values.min(), values.max()
    assert low == lo and high == hi and mean == values.mean(dtype=np.float64)
    assert abs(sigma-values.std(dtype=np.float64)) < 1e-12
    bins = ((values-lo)/(hi-lo)*np.float32(65535)+np.float32(.5)).astype(int)
    idx = np.searchsorted(np.bincount(bins,minlength=65536).cumsum(),len(values)//2+1)
    expected = lo+(hi-lo)*np.float32(idx)/np.float32(65535)
    assert np.float32(median)==expected, (median,expected)


def measured(cli, path, command, folder, okay):
    start = time.monotonic()
    p = subprocess.run(['/usr/bin/time','-l',cli,command,path],cwd=folder,
                       timeout=180,capture_output=True)
    wall = time.monotonic()-start
    assert p.returncode == (0 if okay else 1), (command,path.name,p.returncode)
    if not okay:
        assert not p.stdout, (command,path.name,p.stdout[:60])
    rss = int(re.search(rb'(\d+)\s+maximum resident set size',p.stderr)[1])
    return p.stdout,wall,rss


def series(cli, cases, folder, n):
    results = {}
    failed = []
    for label,path,reference in cases:
        original = sha256(path)
        for command in ('info','header'):
            key = label+'-'+command
            report,_,_ = measured(cli,path,command,folder,True)
            if command=='info' and reference is not None:
                manual(reference[0],report,reference[1])
            runs = [measured(cli,path,command,folder,True) for _ in range(n)]
            assert all(x==report for x,_,_ in runs)
            times,peaks = zip(*[(t,r) for _,t,r in runs])
            sha = hashlib.sha256(report).hexdigest()
            results[key] = dict(input=original,report=sha,seconds=times,rss=peaks)
            print(key,statistics.median(peaks),max(peaks),
                  *(round(f(times),5) for f in (statistics.median,min,max)),sha,flush=True)
            if max(peaks)>=32*1024**2:
                failed.append(key)
        assert original==sha256(path)
    return results,failed


def extras(cli, folder, bias, comparison):
    data = np.arange(523*509,dtype='i4').reshape(509,523)-220000
    for name,pixels in [('constant',np.zeros(data.shape,dtype='f8')-7.5),
                        ('scaled',data),('rgb',np.stack([data,-data,data+1]).astype('f4'))]:
        p = folder/(name+'.image')
        fits.writeto(p,pixels,header=fits.Header({'FILTER':'H-alpha'}))
        if name=='scaled':
            with fits.open(p,mode='update',do_not_scale_image_data=True) as hdus:
                hdus[0].header['BSCALE']=.125
                hdus[0].header['BZERO']=17.5
    jpg = folder/'still.fits'
    shutil.copyfile(Path(__file__).resolve().parents[1]/'assets/orion.jpg',jpg)
    ser = folder/'test.SER'
    header = bytearray(178)
    header[:14]=b'LUCAM-RECORDER'
    struct.pack_into('<7I',header,14,0,0,0,503,517,16,2)
    ser.write_bytes(header+np.arange(503*517*2,dtype='<u2').tobytes())
    for p in [*sorted(folder.glob('*.image')),jpg,ser]:
        sha = sha256(p)
        for command in ('header','info'):
            text,_,_ = measured(cli,p,command,folder,True)
            comparison[p.name+command]=[sha,hashlib.sha256(text).hexdigest()]
        assert sha==sha256(p)

    bad = []
    f = folder/'rgb.image'
    short = folder/'truncated.fits'
    short.write_bytes(f.read_bytes()[:2880+3*data.size*4-1])
    bad.append(short)
    for value,name in [(np.nan,'nan'),(np.inf,'infinite')]:
        late=folder/(name+'.fit')
        bad_data = np.stack([data,-data,data+1]).astype('f4')
        bad_data[-1,-1,-1] = value
        fits.writeto(late,bad_data,header=fits.Header({'OBJECT':'broken'}))
        bad.append(late)
    # Mutate only this private copy's final compressed row descriptor.
    broken = folder/'row.fits.fz'
    shutil.copyfile(bias,broken)
    with fits.open(broken,disable_image_compression=True) as hdus:
        at = hdus.fileinfo(1)['datLoc']+(hdus[1].header['NAXIS2']-1)*8
    with broken.open('r+b') as out:
        out.seek(at)
        out.write(b'\0'*4)
    bad.append(broken)
    for p in bad:
        sha=sha256(p)
        for command in ('header','info'):
            measured(cli,p,command,folder,False)
        assert sha==sha256(p)
    print('Format fallback, RGB tails, constants, scaling and eight refusals passed',flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('cli','raw','master','summary'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--baseline',type=Path)
    args = parser.parse_args()
    cli=args.cli.resolve()
    raw=args.raw.resolve()
    bias=raw/'92418509.fits.fz'
    plan=json.loads((Path(__file__).resolve().parents[1]/'tracking/sutherland-plan.json').read_text())
    light=raw/(str(next(r[0] for r in plan if r[5]=='development'))+'.fits.fz')
    comparison={}
    with tempfile.TemporaryDirectory() as work:
        folder=Path(work)
        extras(cli,folder,bias,comparison)
        cases=[]
        for k in (1,10):
            shape=(1536*k,4096)
            row=(np.arange(4096,dtype='f4')%2048-1024)*.25+2.5
            out=folder/f'ramp{k}.fit'
            fits.writeto(out,np.tile(row,(shape[0],1)),header=fits.Header({'OBJECT':'ramp'}))
            cases.append((f'ramp{k}',out,(row,shape)))
        cases.extend([('master',args.master.resolve(),None),('rice16',bias,None),('rice32',light,None)])
        runs,failed=series(cli,cases,folder,5)
    result=dict(runs=runs,extra=comparison)
    with args.summary.open('x') as out:
        json.dump(result,out,indent=2)
    if args.baseline:
        before=json.loads(args.baseline.read_text())
        assert before['extra']==comparison and runs.keys()==before['runs'].keys()
        for key,row in runs.items():
            for field in ('input','report'):
                assert row[field]==before['runs'][key][field], (key,field)
        print('All prior inputs and reports are byte-identical')
    assert not failed, failed


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
