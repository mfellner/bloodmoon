"""Reproduce the NGC 1365 detector-grid comparison in tracking/lco-night.md."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import shutil
import subprocess
import time
from urllib.parse import urlparse
import urllib.request

from astropy.io import fits
import numpy as np


MANIFEST = Path(__file__).resolve().parents[1] / 'tracking/lco-night.json'
SHAPE = (6388, 9552)
SPLITS = ('development', 'validation', 'combined')


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024**2), b''):
            digest.update(chunk)
    return digest.hexdigest()


def source(root, row):
    return root / f"{int(row['id'])}.fits.fz"


def obtain(root, row):
    """Fetch one public original, never print the temporary delivery URL."""
    out = source(root, row)
    if out.exists():
        return
    url = f"https://archive-api.lco.global/frames/{int(row['id'])}/"
    try:
        with urllib.request.urlopen(url, timeout=60) as f:
            frame = json.load(f)
        assert frame['id'] == row['id'] and frame['RLEVEL'] == 0
        assert frame['filename'] == row['filename']
        assert urlparse(frame['url']).scheme == 'https'
        tmp = out.with_suffix('.partial')
        with tmp.open('xb') as dest:
            try:
                with urllib.request.urlopen(frame['url'], timeout=180) as f:
                    assert urlparse(f.geturl()).scheme == 'https'
                    for chunk in iter(lambda: f.read(1024**2), b''):
                        if dest.tell() + len(chunk) > 240_000_000:
                            raise ValueError('File exceeds the expected size')
                        dest.write(chunk)
            except Exception:
                tmp.unlink()
                raise
        if sha256(tmp) != row['sha256']:
            tmp.unlink()
            raise ValueError('Unexpected archive version')
        tmp.chmod(0o400)
        out.hardlink_to(tmp)
        tmp.unlink()
    except Exception:
        raise RuntimeError(f"Check public access, destination and digest for {row['id']}") from None


def verify_sources(root, rows):
    for row in rows:
        path = source(root, row)
        if sha256(path) != row['sha256']:
            raise ValueError(f"Unexpected input {row['id']}")
    print('All', len(rows), 'original digests verified', flush=True)


def timed_group(command, cwd, log, timeout):
    """Stop only this timed job and its children if the measurement aborts."""
    with subprocess.Popen(['/usr/bin/time', '-l', *command], cwd=cwd,
                          stdout=log, stderr=subprocess.STDOUT, start_new_session=True) as proc:
        try:
            return proc.wait(timeout=timeout)
        except BaseException:
            # Killing just time leaves a running child writing into scratch.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            raise


def measure(cli, root, name, args, expected=0):
    start = time.monotonic()
    with (root / (name+'.log')).open('xb') as log:
        code = timed_group([cli, *args], root, log, 2400)
    elapsed = time.monotonic()-start
    text = (root/(name+'.log')).read_text()
    rss = int(re.search(r'(\d+)\s+maximum resident', text)[1])
    print(name, 'exit', code, 'seconds', round(elapsed, 3), 'peak bytes', rss, flush=True)
    if code != expected:
        raise RuntimeError(f'Check {name}.log')
    return elapsed, rss


def reduced_files(root, rows):
    return [root/'trim'/f"{r['id']}.fits" for r in rows]


def run(cli, root, raw, selected, controls, checkpoint):
    root.mkdir()
    (root/'trim').mkdir()
    lights = [source(raw,r) for r in selected if r['role']=='L']
    settings = '--masters=median:median:median:night'
    for row in controls:
        bad = root/'unexpected.fits'
        check = subprocess.run([cli, 'calibrate', 'LL'+row['role'], 'mean', bad, settings,
                                *lights[:2], source(raw,row)], cwd=root, capture_output=True, timeout=90)
        assert check.returncode == 1 and not bad.exists(), row['id']
        assert b'dimensions' in check.stderr+check.stdout, (row['id'],check.stderr[:100])
    print('Subframe controls rejected', len(controls), flush=True)
    inputs = [source(raw,r) for r in selected]
    measure(cli, root, 'trim', ['batch','trim','{name}.fits','trimsec=24,0,0,0','--',*inputs])
    frames = reduced_files(root,selected)
    print('Trimmed bytes', sum(p.stat().st_size for p in frames), flush=True)
    roles = ''.join(r['role'] for r in selected)
    args = [settings, *frames]
    if checkpoint:
        args.insert(1,'--checkpoint=night.bmresume')
    measure(cli,root,'calibrate',['calibrate',roles,'mean','master.fit',*args])
    if checkpoint:
        measure(cli,root,'replay',['calibrate',roles,'mean','replay.fit',*args])
        assert sha256(root/'master.fit') == sha256(root/'replay.fit')
    measure(cli,root,'reopen',['info','master.fit'])


def compare(raw, root, selected):
    groups = {k: [] for k in 'LDBF'}
    sat = Counter()
    for r, path in zip(selected, reduced_files(root, selected)):
        # Open via CFITSIO-backed Astropy, independently of Blood.
        original = fits.getdata(source(raw,r))
        assert original.shape == (6422,9600)
        data = fits.getdata(path, memmap=True)
        assert data.shape == SHAPE
        for y in range(0, SHAPE[0], 128):
            region = slice(y,min(y+128,SHAPE[0]))
            np.testing.assert_array_equal(data[region],original[34:,24:9576][region])
            sat[r['role']] += int((data[region] >= 60000).sum())
        groups[r['role']].append(data)
        del original
    print('Decoded and trimmed samples', len(selected)*int(np.prod(SHAPE)),
          'at or above 60000 ADU by role', dict(sat), flush=True)

    def tiles():
        for y in range(0,SHAPE[0],64):
            yield slice(y,min(y+64,SHAPE[0]))

    def master(role, region):
        block = np.stack([m[region] for m in groups[role]])
        return np.median(block, axis=0, overwrite_input=True).astype('f4')

    flat = np.empty(SHAPE, dtype='f4')
    for region in tiles():
        flat[region] = master('F',region)-master('B',region)
    mean = flat.mean(dtype='f8')
    print('Bias-corrected median flat min', flat.min(), 'mean', mean,
          'max', flat.max(), 'nonpositive', np.count_nonzero(flat<=0), flush=True)
    assert np.all(flat > 0) and np.isfinite(mean)
    result = fits.getdata(root/'master.fit', memmap=True)
    assert result.shape == SHAPE
    nnegative = 0
    different = 0
    max_error = 0.
    for region in tiles():
        dark = master('D',region)
        divisor = (flat[region].astype('f8')/mean).astype('f4')
        acc = np.zeros_like(divisor, dtype='f8')
        for light in groups['L']:
            acc += (light[region]-dark)/divisor
        expected = (acc/len(groups['L'])).astype('f4')
        got = result[region].astype('f4')
        nnegative += int(np.count_nonzero(got < 0))
        different += int(np.count_nonzero(got != expected))
        max_error = max(max_error,float(np.max(np.abs(got-expected))))
        np.testing.assert_array_max_ulp(got, expected, 1)
        np.testing.assert_array_equal(got, expected)
    print('Master samples', result.size, 'negative', nnegative, 'different', different,
          'max absolute error', max_error, 'SHA-256', sha256(root/'master.fit'), flush=True)


def main():
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cli', type=Path)
    parser.add_argument('raw', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--split', choices=SPLITS, default='development')
    parser.add_argument('--fetch', action='store_true')
    parser.add_argument('--checkpoint', action='store_true')
    parser.add_argument('--verify-only', action='store_true')
    args = parser.parse_args()
    raw,root = args.raw.resolve(),args.output.resolve()
    rows = json.loads(MANIFEST.read_text())
    assert len(rows)==len({r['id'] for r in rows})==111
    if args.fetch:
        raw.mkdir(exist_ok=True)
        for row in rows:
            obtain(raw,row)
    verify_sources(raw,rows)
    controls = [r for r in rows if r['split']=='control']
    selected = [r for r in rows if r['split']=='calibration' or
                (r['role']=='L' and args.split in (r['split'],'combined'))]
    counts = Counter(r['role'] for r in selected)
    assert counts == Counter(L=dict(development=8,validation=9,combined=17)[args.split],
                             D=10, B=30, F=5)
    print(args.split, counts, flush=True)
    if not args.verify_only:
        need = len(selected)*int(np.prod(SHAPE))*4 + 3*2**30
        if shutil.disk_usage(root.parent).free < need:
            raise OSError('Insufficient free space')
        run(args.cli.resolve(),root,raw,selected,controls,args.checkpoint)
    compare(raw,root,selected)
    verify_sources(raw,rows)


if __name__ == '__main__':
    main()
