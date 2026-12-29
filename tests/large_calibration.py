"""Time native disk work on two public full frames and large synthetic groups."""
import argparse
from collections import defaultdict
import hashlib
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

from astropy.io import fits
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CONTROLS = {
    92418509: '9bc7adcc083003a11f64c923fe9b20f1511946cc5d0dc1ff8f4526c439afcd70',
    92418510: '0c084401d67e6ff25fe52f78920f972f2aae2d0c1594e55b63c533c963cf6385',
}


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def build(root, source):
    root.mkdir()
    for name in ('package.blood', 'package.lock'):
        shutil.copyfile(source/name, root/name)
    shutil.copytree(source/'src', root/'src')
    main = root/'src/main.blood'
    main.write_text(main.read_text().split('pub fn main()')[0])
    shutil.copyfile(ROOT/'tests/large_calibration.blood.in', root/'src/timed.blood')
    subprocess.run(['blood','pkg','fetch'], cwd=root, check=True)
    subprocess.run(['blood','build','-o','trial'], cwd=root, check=True)


def controls(raw):
    paths = []
    for key, sha in CONTROLS.items():
        p = raw/f'{key}.fits.fz'
        assert digest(p) == sha
        h = fits.getheader(p,1)
        assert h['OBSTYPE'] == 'BIAS' and (h['NAXIS1'],h['NAXIS2']) == (9600,6422)
        paths.append(p)
    return paths


def synthetic(folder):
    folder.mkdir()
    rng = np.random.default_rng(744921)
    paths = []
    for i in range(131):
        data = rng.integers(-4000,4001,(512,512)).astype('f4')/8
        data[:,0] = 17
        data[:8,1] = i
        data[8:16,1] = -i
        if i%7 == 0:
            data[1::11,2::8] += 30000
        p = folder/f'photo-{i}.fits'
        fits.writeto(p,data)
        p.chmod(0o400)
        paths.append(p)
    return paths


def check_masters(paths, folder):
    lights = [fits.getdata(p).astype('f4') for p in paths[:2]]
    for mode in ('mean','median','mad'):
        result = fits.getdata(folder/mode/'result.fit')
        for y in range(0,512,32):
            rows = slice(y,y+32)
            x = np.stack([fits.getdata(p,memmap=True)[rows] for p in paths[2:]]).astype('f8')
            if mode == 'mean':
                master = x.mean(axis=0)
            else:
                master = np.median(x,axis=0)
                if mode == 'mad':
                    diff = abs(x-master)
                    limit = 3*1.4826*np.median(diff,axis=0)
                    master = np.mean(x,axis=0,where=diff<=limit)
            a,b = (x[rows]-master.astype('f4') for x in lights)
            ref = ((a.astype('f8')+b)/2).astype('f4')
            np.testing.assert_array_equal(result[rows], ref)
        print(mode,'NumPy exact',flush=True)


def check_weighted(paths, result):
    # Recover the upper median bin via the exact ordered sample. The bin
    # mapping is monotone. Restrict its float32 rounding to that one value.
    values = [fits.getdata(path) for path in paths]
    output = fits.getdata(result, memmap=True)
    levels, noise = [], []
    for frame in values:
        assert frame.shape == output.shape
        data = frame.ravel()
        n, width = data.size, frame.shape[1]
        if data.dtype == np.uint16:
            hist = np.zeros(65536, dtype=np.int64)
            for i in range(0,n,1<<20):
                hist += np.bincount(data[i:i+(1<<20)], minlength=65536)
            center = np.searchsorted(np.cumsum(hist), n//2, side='right')
        else:
            center = np.partition(data, n//2)[n//2]
        lo, hi, mid = map(np.float32, (data.min(), data.max(), center))
        level = lo
        if hi > lo:
            maximum = np.float32(65535)
            rank = np.floor((mid-lo)/(hi-lo)*maximum+np.float32(.5))
            level = lo+(hi-lo)*rank/maximum
        levels.append(float(level))
        i = np.arange(1,n,1+n//65536)
        j = i-np.where(i%width == 0,width,1)
        noise.append(np.median(abs(data[i].astype('f8')-data[j].astype('f8'))))
    typical = np.median([s for s in noise if s > 0] or [1.0])
    weights = [1.0/max(s or typical, typical*.1)**2 for s in noise]
    for y in range(0,output.shape[0],64):
        rows = slice(y,y+64)
        total = np.zeros_like(output[rows], dtype='f8')
        for sample, sky, weight in zip(values,levels,weights,strict=True):
            total += (sample[rows].astype('f8')+(levels[0]-sky))*weight
        expected = (total/sum(weights)).astype('f4')
        np.testing.assert_array_equal(output[rows],expected)
    print(result.parent.name,'NumPy exact',output.size,flush=True)


def interrupt(cli, paths, folder, expected, prior):
    # SIGKILL only the child spawned here. All output and checkpoint
    # destinations are new files inside this disposable test directory.
    folder.mkdir()
    target = folder/'recovered.fit'
    cp = folder/'interrupted.bmresume'
    tile = 2097152//len(paths)
    args = ['calibrate','LL'+'B'*(len(paths)-2),'mean',target,
            '--masters=mad:median:median','--checkpoint='+cp.name,*paths]
    for binary, sentinel, count in [(cli,cp,0),(prior or cli,folder/(cp.name+'.tile.0'),1)]:
        with subprocess.Popen([binary,*args], cwd=folder, stdout=subprocess.DEVNULL,
                              stderr=subprocess.PIPE) as child:
            try:
                stop = time.monotonic()+120
                while child.poll() is None and not sentinel.exists():
                    if time.monotonic() > stop:
                        raise TimeoutError('No checkpoint')
                    time.sleep(.002)
                time.sleep(.02)
                assert child.poll() is None, child.stderr.read()[:180]
                child.kill()
                assert child.wait(timeout=10) < 0 and not target.exists()
            finally:
                if child.poll() is None:
                    child.kill()
        published = sorted(folder.glob(cp.name+'.tile.*'))
        assert len(published) == count, published
        assert all(p.stat().st_size == 24+4*tile for p in published)
        print('Interrupted with',count,'complete tiles',flush=True)
    for replay in (False,True):
        proc = subprocess.run([cli,*args],cwd=folder,capture_output=True,timeout=120)
        assert proc.returncode == 0, proc.stderr[:180]
        assert digest(target) == digest(expected)
        assert len(list(folder.glob(cp.name+'.tile.*'))) == math.ceil(512*512/tile)
        target.unlink()
        print('Complete replay' if replay else 'Recovered','exact',flush=True)


def trial(app, paths, mode, root, baseline=None):
    root.mkdir()
    roles = 'L'*len(paths) if mode=='weighted' else 'LL'+'B'*(len(paths)-2)
    with (root/'timing.csv').open('x') as out, (root/'report.log').open('x') as log:
        subprocess.run(['/usr/bin/time','-l',app,mode,roles,*paths], cwd=root,
                       check=True, stdout=out, stderr=log, timeout=600)
    rss = int(re.search(r'(\d+)\s+maximum resident',(root/'report.log').read_text())[1])
    timing = defaultdict(list)
    for line in (root/'timing.csv').read_text().splitlines():
        label,ns = line.split(',')
        timing[label].append(int(ns)/1e6)
    assert len(timing['Headers'])==len(paths) and timing['Integrate']
    bad = []
    for label,series in timing.items():
        p95 = sorted(series)[math.ceil(.95*len(series))-1]
        print(root.name,label,len(series),round(p95,2),round(max(series),2),'ms',flush=True)
        if label not in ('Total','Save') and (p95>100 or max(series)>500):
            bad.append(label)
    sha = digest(root/'result.fit')
    print(root.name,'RSS',rss,'SHA-256',sha,'over limits',bad,flush=True)
    if baseline:
        assert digest(baseline/root.name/'result.fit') == sha
    return bad


def main():
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--source',type=Path,default=ROOT)
    parser.add_argument('--baseline',type=Path)
    parser.add_argument('--cli',type=Path,help='Run the process interruption and retry test')
    parser.add_argument('--prior',type=Path,help='Write the first complete tile with the previous CLI')
    args=parser.parse_args()
    if args.prior and not args.cli:
        parser.error('--prior requires --cli')
    raw=args.raw.resolve()
    rows=controls(raw)
    root=args.output.resolve()
    root.mkdir()
    failed=[]
    with tempfile.TemporaryDirectory() as work:
        app=Path(work)/'app'
        build(app,args.source.resolve())
        paths=synthetic(Path(work)/'generated')
        for name,group,rule in [('full',rows,'weighted'),
                                ('mean',paths,'mean'),('median',paths,'median'),('mad',paths,'mad'),
                                ('long',paths,'weighted')]:
            failed.extend((name,k) for k in trial(app/'trial',group,rule,root/name,args.baseline))
        check_masters(paths,root)
        check_weighted(rows,root/'full/result.fit')
        check_weighted(paths,root/'long/result.fit')
        if args.cli:
            interrupt(args.cli.resolve(),paths,Path(work)/'restart',root/'mad/result.fit',
                      args.prior.resolve() if args.prior else None)
    assert controls(raw)==rows
    assert not failed, failed


if __name__ == '__main__':
    main()
