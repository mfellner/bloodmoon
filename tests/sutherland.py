"""Audit one Sutherland acquisition and its five-read calibration, with Astropy."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from astropy.io import fits
import numpy as np

from lco import measure, obtain, sha256, source

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT/'tracking/sutherland-plan.json'
DIGEST = '93731c79c1ae112c9a73f7f8a0c1b7d35519b25149723135cd53335011789175'
HASHES = ROOT/'tracking/sutherland.json'
CHOICE = '--masters=median:median:median:night'
SIZE = (2400, 2400)
ROLE = dict(EXPOSE='L', BIAS='B', DARK='D', SKYFLAT='F')
TARGET = 'WISE J151344.9-591600'


def inventory(raw, split, fetch=False):
    """The default never reads even-numbered science images."""
    assert sha256(PLAN) == DIGEST
    rows = json.loads(PLAN.read_text())
    manifest = json.loads(HASHES.read_text())
    info = {i: (name, size, digest) for i, name, size, digest in manifest}
    assert len(info) == len(manifest)
    for i, timestamp, kind, seconds, band, use, md5 in rows:
        if use in ('development', 'validation') and split not in ('combined', use):
            continue
        name, size, digest = info[i]
        row = dict(id=i, filename=name, sha256=digest)
        p = source(raw, row)
        if fetch:
            obtain(raw, row)
        assert p.stat().st_size == size and sha256(p) == digest, i
        with p.open('rb') as f:
            assert hashlib.file_digest(f, 'md5').hexdigest() == md5
        h = fits.getheader(p, 1)
        when = datetime.fromisoformat(h['DATE-OBS']).replace(tzinfo=timezone.utc)
        assert when == datetime.fromisoformat(timestamp)
        assert (when-timedelta(hours=12)).date().isoformat() == '2026-03-11'
        assert (h['OBSTYPE'], h['EXPTIME'], h['FILTER']) == (kind, seconds, band)
        assert (h['INSTRUME'], h['GAIN'], h['CCDSTEMP'], h['CCDSUM']) == ('sq39', .78, 1., '1 1')
        assert (h['CCDSEC'], h['DETSEC']) == ('[1:9600,1:6422]', 'UNKNOWN')
        central = h['CONFMODE'] == 'central30x30'
        if central:
            assert (h['NAXIS2'], h['NAXIS1']) == SIZE
            assert h['DATASEC'] == h['TRIMSEC'] == '[1:2400,1:2400]'
        else:
            assert h['CONFMODE'] == 'full_frame'
            assert (h['NAXIS2'], h['NAXIS1']) == (6422, 9600)
        code = ROLE[h['OBSTYPE']]
        # Derive membership independently of both the archive split and the app.
        match = central and dict(L=h['OBJECT'] == TARGET and band == 'zs' and seconds == 300,
                                 B=seconds == 0, D=seconds == 300, F=band == 'zs')[code]
        summed = code == 'L' and match
        n = 5 if summed else 1
        assert h['NSUBREAD'] == n and h['SUBREAD'] == summed
        assert h['SATURATE'] == 60000*n and h['BITPIX'] == (32 if summed else 16)
        assert match == (central and use != 'control')
        yield p, code, match, central, when


def selection(rows):
    chosen = [(p, code) for c in 'LBDF' for p, code, good, _, _ in rows if code == c and good]
    return [p for p, _ in chosen], ''.join(c for _, c in chosen)


def check_roster(rows, split):
    k = 2 if split == 'combined' else 1
    assert len(rows) == 164+23*k
    assert sum(central for _, _, _, central, _ in rows) == 89+23*k
    paths, roles = selection(rows)
    assert roles == 'L'*(23*k)+'B'*34+'D'*10+'F'*5
    nights = Counter(t.day for _, c, good, _, t in rows if c == 'L' and good)
    assert nights == {11: 6*k, 12: 17*k}
    print('verified originals', len(rows), 'included', len(paths), 'excluded', len(rows)-len(paths),
          'lights by UTC day', dict(nights), 'input bytes', sum(p.stat().st_size for p in paths), flush=True)


def browser_roster(rows, root):
    # The full detector exceeds the published 12 MP per-image web limit.
    # Include every central-window control without altering the inputs.
    paths, roles = selection(rows)
    yes = [(p.name, sha256(p), c, True) for p, c in zip(paths, roles, strict=True)]
    no = [(p.name, sha256(p), c, False) for p, c, good, central, _ in rows if central and not good]
    assert len(no) == 40
    record = dict(rows=yes+no, sha256=sha256(root/'master.fit'))
    with (root/'review.json').open('x') as out:
        json.dump(record, out)


def decode(cli, paths, root):
    """Check all selected physical integer samples. Keep one export at a time."""
    total = 0
    with tempfile.TemporaryDirectory(dir=root) as work:
        new = Path(work)/'roundtrip.fits'
        for p in paths:
            subprocess.run([cli, 'process', p, new], cwd=work, capture_output=True, check=True, timeout=120)
            values, h = fits.getdata(p, header=True)
            result, cards = fits.getdata(new, header=True)
            assert values.shape == result.shape == SIZE
            assert np.all(values == np.trunc(values))
            np.testing.assert_array_equal(values.astype('f8'), result.astype('f8'))
            for key in ('DATE-OBS', 'GAIN', 'CCDSTEMP', 'CCDSUM', 'CONFMODE', 'OBSTYPE',
                        'INSTRUME', 'SUBREAD', 'NSUBREAD', 'EXPTIME', 'SATURATE', 'FILTER'):
                assert cards[key] == h[key], (p.name, key)
            assert cards['BITPIX'] == -32
            total += values.size
            new.unlink()
    print('exact detector samples', total, flush=True)


def reference(paths, roles, output):
    groups = defaultdict(list)
    for p, c in zip(paths, roles, strict=True):
        groups[c].append(p)

    def median(key):
        data = np.stack([fits.getdata(p) for p in groups[key]])
        return np.median(data, axis=0, overwrite_input=True).astype('f4')

    bias = median('B')
    thermal = median('D')-bias
    flat = median('F')-bias
    assert flat.min() > 0
    flat = (flat.astype('f8')/flat.mean(dtype='f8')).astype('f4')
    total = np.zeros(SIZE, dtype='f8')
    peak, saturated = 0, 0
    for p in groups['L']:
        a, h = fits.getdata(p, header=True)
        peak = max(peak, int(a.max()))
        saturated += np.count_nonzero(a >= h['SATURATE'])
        total += ((a.astype('f4') - h['NSUBREAD']*bias) - thermal) / flat
    expected = (total/len(groups['L'])).astype('f4')
    result = fits.getdata(output).astype('f4')
    assert result.shape == SIZE and np.isfinite(result).all()
    changed = np.count_nonzero(result != expected)
    print('peak ADU', peak, 'saturated samples', saturated, 'negative results',
          np.count_nonzero(result < 0), 'changed pixels', changed,
          'worst ADU', float(np.max(np.abs(result-expected))), flush=True)
    np.testing.assert_array_max_ulp(result, expected, maxulp=1)
    assert np.count_nonzero(result < 0) == np.count_nonzero(expected < 0)


def command(paths, roles, output, *options):
    return ['calibrate', roles, 'mean', output, CHOICE, *options, *paths]


def failures(cli, paths, roles, root, *, missing_bias_dark=None):
    def reject(name, args, reason):
        measure(cli, root, name, args, expected=1)
        assert reason in (root/(name+'.log')).read_text(), name
        assert not (root/'rejected.fit').exists()

    first = {c: paths[roles.index(c)] for c in 'BDF'}
    short = [*paths[:2], first['B'], first['D'], first['F']]
    # Each tested light must differ in read count from the selected dark
    # to require a bias. Single-read cameras supply a disposable summed dark.
    missing = [*short[:2], missing_bias_dark or first['D'], first['F']]
    reject('missing-bias', command(missing, 'LLDF', 'rejected.fit'), 'Add bias')
    separate = command(paths, roles, 'rejected.fit')
    separate[4] = CHOICE.replace(':night', ':date')
    reject('split-midnight', separate, 'Input')
    for test, key, value in [('dark-length', 'EXPTIME', 299), ('detector', 'CONFMODE', 'offset'),
                             ('wrong-read', 'NSUBREAD', 5), ('wrong-night', 'DATE-OBS', '2026-03-12T12:00:00')]:
        copy = root/(test+'.fits.fz')
        shutil.copyfile(first['D'], copy)
        with fits.open(copy, mode='update', disable_image_compression=True) as hdus:
            hdus[1].header[key] = value
        reject(test, command([*short[:3], copy, short[4]], 'LLBDF', 'rejected.fit'),
               'detector' if test == 'detector' else 'Input')
    flat, h = fits.getdata(first['F'], header=True)
    flat[0, 0] = 0
    fits.writeto(root/'hole.fits', flat, h)
    reject('bad-flat', command(short[:4]+['hole.fits'], 'LLBDF', 'rejected.fit'), 'non-positive flat')
    before = sha256(root/'master.fit')
    measure(cli, root, 'collision', command(paths, roles, 'master.fit'), expected=1)
    assert sha256(root/'master.fit') == before


def restart(cli, paths, roles, root):
    """Stop only a child owned by this test, after two distinct durable tiles."""
    copy = root/'copy.fits.fz'
    shutil.copyfile(paths[0], copy)
    check = 'night.bmresume'
    tile_size = min(131072, 2097152//len(paths))
    cmd = command([copy, *paths[1:]], roles, 'resumed.fit', '--checkpoint='+check)
    for k in (0, 4):
        tile = root/f'{check}.tile.{k*tile_size}'
        assert not tile.exists()
        with subprocess.Popen([cli, *cmd], cwd=root, stdout=subprocess.DEVNULL,
                              stderr=subprocess.PIPE) as child:
            try:
                stop = time.monotonic()+240
                while child.poll() is None and not tile.exists():
                    if time.monotonic() > stop:
                        raise TimeoutError('No published tile')
                    time.sleep(.002)
                assert child.poll() is None, child.stderr.read()[:180]
                child.terminate()
                assert child.wait(timeout=10) < 0 and not (root/'resumed.fit').exists()
            finally:
                if child.poll() is None:
                    child.kill()
        print('Interrupted after', len(list(root.glob(check+'.tile.*'))), 'published tiles', flush=True)

    def rejected(name, args, reason):
        measure(cli, root, name, args, expected=1)
        assert reason in (root/(name+'.log')).read_text(), name
        assert not (root/'resumed.fit').exists()

    stale = cmd.copy()
    stale[-1], stale[-2] = stale[-2], stale[-1]
    rejected('reordered', stale, 'matching source')
    stale = cmd.copy()
    stale[4] = CHOICE.replace('median:', 'mean:', 1)
    rejected('new-settings', stale, 'matching source')
    for path, label in ((copy, 'input'), (tile, 'tile')):
        stamp = path.stat()
        good = path.read_bytes()
        bad = bytearray(good)
        bad[len(bad)//2] ^= 1
        path.write_bytes(bad)
        os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        rejected('changed-'+label, cmd, 'matching source')
        path.write_bytes(good)
        os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    assert sha256(copy) == sha256(paths[0])
    measure(cli, root, 'resumed', cmd)
    cmd[3] = 'replayed.fit'
    measure(cli, root, 'replayed', cmd)
    assert sha256(root/'master.fit') == sha256(root/'resumed.fit') == sha256(root/'replayed.fit')
    disk = sum(p.stat().st_size for p in root.glob(check+'*'))
    print('restart bytes', disk, 'master sha256', sha256(root/'master.fit'), flush=True)


def trial(cli, paths, roles, root, verify_pixels=True, interrupt=True):
    root.mkdir()
    if verify_pixels:
        decode(cli, paths, root)
    measure(cli, root, 'strict', command(paths, roles, 'master.fit'))
    reference(paths, roles, root/'master.fit')
    measure(cli, root, 'reopen', ['info', 'master.fit'])
    measure(cli, root, 'export', ['process', 'master.fit', 'export.fit'])
    np.testing.assert_array_equal(fits.getdata(root/'master.fit'), fits.getdata(root/'export.fit'))
    failures(cli, paths, roles, root)
    if interrupt:
        restart(cli, paths, roles, root)


def main():
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cli', type=Path)
    parser.add_argument('raw', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--fetch', action='store_true', help='Download missing public originals')
    parser.add_argument('--split', choices=['development','validation','combined'], default='development')
    args = parser.parse_args()
    raw = args.raw.resolve()
    raw.mkdir(exist_ok=True)
    rows = list(inventory(raw, args.split, args.fetch))
    check_roster(rows, args.split)
    trial(args.cli.resolve(), *selection(rows), args.output.resolve())
    assert rows == list(inventory(raw, args.split))
    browser_roster(rows, args.output.resolve())


if __name__ == '__main__':
    main()
