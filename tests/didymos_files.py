"""Acquire and verify one complete pre-selected Didymos band, caching only verified files."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import time

from astropy.io import fits
import numpy as np

from didymos_clock import clocks, KEYS
from didymos_inputs import BASE, GROUP, PREFIX, plan


LENGTH = 25920+((4096*4096*4+2879)//2880)*2880


def digest(path, algorithm='sha256'):
    with path.open('rb') as f:
        return hashlib.file_digest(f,algorithm).hexdigest()


def filename(n):
    if not isinstance(n,int) or not 146 <= n <= 211:
        raise ValueError('Outside the fixed sequence')
    return PREFIX+f'{n:04d}-e92.fits'


def validate(path,row,header):
    assert not path.is_symlink() and path.is_file() and path.stat().st_size==LENGTH
    assert digest(path,'md5')==row['md5']
    with fits.open(path,memmap=True) as hdus:
        assert len(hdus)==1 and hdus[0].fileinfo()['datLoc']==25920
        image=hdus[0]
        h=image.header
        assert h['SIMPLE'] and h['BITPIX']==-32 and h['NAXIS']==2
        assert h.get('BZERO',0)==0 and h.get('BSCALE',1)==1
        assert h['OBJECT']=='65803' and h['OBSTYPE']=='EXPOSE'
        assert h['WCSERR']==0 and h['RADESYS']=='ICRS'
        assert h['CTYPE1']=='RA---TPV' and h['CTYPE2']=='DEC--TPV'
        for k in KEYS:
            assert h.count(k)==1
            if k=='REQNUM':
                assert int(h[k])==int(header[k])
            else:
                assert h[k]==header[k], (row['number'],k)
        assert h['FILTER']==row['band'] and h['EXPTIME']==row['seconds']
        assert h['GAIN']==1. and h['RDNOISE']>0 and 0<h['MAXLIN']<=h['SATURATE']
        assert h['DATASEC']=='[1:4096,1:4096]'
        assert h.count('CHECKSUM')==h.count('DATASUM')==1
        assert image.verify_checksum()==image.verify_datasum()==1
        z=image.data
        assert z.shape==(4096,4096) and z.dtype==np.dtype('>f4')
        assert np.isfinite(z).all()
        return dict(number=row['number'],sha256=digest(path),md5=row['md5'],
                    samples=z.size,negative=int((z<0).sum()),zeros=int((z==0).sum()),
                    minimum=float(z.min()),maximum=float(z.max()),start=h['DATE-OBS'],
                    exptime=h['EXPTIME'],rdnoise=h['RDNOISE'],linear=h['MAXLIN'])


def obtain(cache,row,download):
    root=cache/row['band']
    root.mkdir(exist_ok=True)
    assert not root.is_symlink()
    n=row['number']
    path=root/filename(n)
    header=json.loads((cache/f'raw-{n}.json').read_bytes())
    if not path.exists():
        if not download:
            raise FileNotFoundError(path.name)
        assert not path.is_symlink() and shutil.disk_usage(root).free > 9*1024**3
        with tempfile.TemporaryDirectory(dir=root) as work:
            part=Path(work)/'frame.part'
            url=BASE+GROUP+path.name
            start=time.monotonic()
            cmd=['curl','-q','--proto','=https','--fail','--silent','--show-error',
                 '--connect-timeout','20','--max-time','1200','--speed-time','120',
                 '--speed-limit','16384','--max-filesize',str(LENGTH),'--output',part,url]
            for attempt in range(3):
                try:
                    subprocess.run(cmd,timeout=1220,check=True)
                    break
                except subprocess.CalledProcessError as e:
                    # Only retry a dropped or stalled transfer. Never reuse
                    # partial bytes, a bad digest or an unverified FITS.
                    if attempt==2 or e.returncode not in (18,28,56):
                        raise
                    print('Incomplete transfer',n,'attempt',attempt+1,'code',e.returncode,flush=True)
                    part.unlink(missing_ok=True)
            result=validate(part,row,header)
            part.chmod(stat.S_IRUSR)
            os.link(part,path)
            print('Seconds',n,round(time.monotonic()-start,2),flush=True)
    else:
        result=validate(path,row,header)
    assert not path.stat().st_mode & 0o222
    print('Checked',n,result['sha256'],flush=True)
    return result


def sources(cache,band,receipt):
    rows=plan(band)
    results=json.loads(receipt.read_bytes())
    paths=[]
    for row,r in zip(rows,results,strict=True):
        assert r['number']==row['number'] and r['md5']==row['md5']
        path=cache/band/filename(r['number'])
        assert not path.is_symlink() and path.stat().st_size==LENGTH
        assert not path.stat().st_mode & 0o222
        assert digest(path)==r['sha256'] and digest(path,'md5')==r['md5']
        paths.append(path)
    return paths


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cache',type=Path)
    arg.add_argument('band',choices=['w','rp'])
    arg.add_argument('receipt',type=Path)
    arg.add_argument('--fetch',action='store_true')
    arg.add_argument('--first',action='store_true')
    a=arg.parse_args()
    assert not a.receipt.exists() and not a.receipt.is_symlink()
    clock=clocks(a.cache)
    assert len(clock)==66
    rows=plan(a.band)
    if a.first:
        assert a.band=='w'
        rows=rows[:1]
    # Fetch at most two independent images at once. Keep the original order
    # and require every receipt before making a band available to the tests.
    with ThreadPoolExecutor(max_workers=2 if a.fetch else 1) as pool:
        result=list(pool.map(lambda row:obtain(a.cache,row,a.fetch),rows))
    print('Samples',sum(r['samples'] for r in result),'negative',sum(r['negative'] for r in result))
    with a.receipt.open('x') as out:
        json.dump(result,out,indent=2)
        out.write('\n')
