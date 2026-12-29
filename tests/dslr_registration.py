"""Reproduce the signed RGB mean from individually calibrated DSLR mosaics.

Use the private scratch copies referenced by tracking/m17.md. This checks
reported sampling, not independent stellar positions or a color transform.
"""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import time

from astropy.io import fits
import numpy as np
import rawpy
from scipy import ndimage

import m17
from dslr import M17, sha
from apophis_means import ulps


def raw_crops(raw, trim, inputs):
    meta = {r['FileName']: r for r in M17}
    paths = {}
    for role, names in inputs.items():
        paths[role] = []
        for name in names:
            item = meta[name]
            path = trim / (Path(name).stem + '.fits')
            assert item['role'] == role
            assert item['ISO'] == (1600 if role in ('dark', 'light') else 200)
            if role in ('dark', 'light'):
                assert item['ExposureTime'] == 300
            a, h = fits.getdata(path, header=True)
            assert h['BITPIX'] == -32 and a.shape == (3744, 5616)
            assert h['BAYERPAT'] == 'GBRG' and h['ISOSPEED'] == item['ISO']
            assert 'DATE-OBS' not in h and h['DATE-LOC'] == item['DateTimeOriginal']
            assert np.isclose(h['EXPTIME'], item['ExposureTime'], rtol=1.e-7, atol=0)
            with rawpy.imread(str(raw / name)) as ref:
                np.testing.assert_array_equal(a, ref.raw_image[56:3800, 168:5784])
            paths[role].append(path)
    return paths


def master(group):
    frames = [fits.getdata(path) for path in group]
    result = np.empty(frames[0].shape, dtype='f4')
    for k in range(0, len(result), 96):
        block = np.array([a[k:k+96] for a in frames], dtype='f8')
        result[k:k+96] = np.median(block, axis=0, overwrite_input=True)
    return result


def detector(paths):
    dark = master(paths['dark'])
    flat = master(paths['flat']) - master(paths['bias'])
    assert flat.min() > 0
    return dark, (flat.astype('f8') / flat.mean(dtype='f8')).astype('f4')


def color(raw, pattern, channel):
    # Count valid same-color neighbors at each edge, without extending
    # coverage beyond the raw sensor. Preserve measured samples.
    mask = np.tile(np.array(list(pattern)).reshape(2, 2) == channel,
                   ((raw.shape[0]+1)//2, (raw.shape[1]+1)//2))
    mask = mask[:raw.shape[0], :raw.shape[1]]
    kernel = np.ones((3, 3))
    count = ndimage.convolve(mask.astype('u1'), kernel, mode='constant')
    values = ndimage.convolve(raw * mask, kernel, output='f8', mode='constant')
    assert count.min() > 0
    values /= count
    np.copyto(values, raw, where=mask)
    return values.astype('f4')


def read_report(path, n):
    with path.open(newline='') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == n
    assert [int(r['light']) for r in rows] == list(range(1, n+1))
    failed = [r['light'] for i, r in enumerate(rows)
              if r['status'] != ('matched' if i else 'reference')]
    assert not failed, ('missing similarity matches', failed)
    transform = np.array([[float(r[k]) for k in ('a', 'b', 'dx_px', 'dy_px')] for r in rows])
    assert np.isfinite(transform).all()
    np.testing.assert_array_equal(transform[0], [1, 0, 0, 0])
    return transform


def reconstruct(paths, transforms, output):
    rgb, header = fits.getdata(output, header=True)
    assert 'BAYERPAT' not in header and header['BITPIX'] == -32
    assert rgb.shape == (3, 3744, 5616) and np.isfinite(rgb).all()
    dark, divisor = detector(paths)
    sums = np.zeros(rgb.shape, dtype='f8')
    counts = np.zeros(rgb.shape[1:], dtype='u2')
    for i, (path, (a, b, x, y)) in enumerate(zip(paths['light'], transforms, strict=True)):
        raw, h = fits.getdata(path, header=True)
        corrected = (raw.astype('f4') - dark) / divisor
        for c, name in enumerate('RGB'):
            channel = color(corrected, h['BAYERPAT'], name)
            if i:
                channel = ndimage.affine_transform(channel, [[a, b], [-b, a]], [y, x],
                                                   order=1, mode='constant', cval=np.nan,
                                                   prefilter=False)
            good = np.isfinite(channel)
            if not c:
                counts += good
            np.add(sums[c], channel, where=good, out=sums[c])
            del channel
        print('Reconstructed light', i+1, flush=True)
    assert counts.min() >= 1 and counts.max() == len(transforms)
    result = dict(sha256=sha(output), coverage=[int(counts.min()), int(counts.max())], channels={})
    for k, name in enumerate('RGB'):
        values = (sums[k] / counts).astype('f4')
        rank = ulps(values, rgb[k])
        result['channels'][name] = dict(pixels=int(rank.size), exact=int((rank == 0).sum()),
            over_one=int((rank > 1).sum()), max_ulp=int(rank.max()),
            max_abs=float(np.abs(rgb[k] - values).max()), negative=int((rgb[k] < 0).sum()))
    return result


def check(raw, trim, inputs, report, output):
    transforms = read_report(report, len(inputs['light']))
    paths = raw_crops(raw, trim, inputs)
    result = reconstruct(paths, transforms, output)
    result['report'] = sha(report)
    return result


def mac_pair(cli, paths, output):
    import reader
    import stack_latency
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        pair = []
        dark, divisor = detector(paths)
        for k in (0, len(paths['light'])-1):
            raw, h = fits.getdata(paths['light'][k], header=True)
            path = root/f'corrected{k}.fit'
            fits.writeto(path, (raw.astype('f4')-dark) / divisor, h)
            pair.append(path)
        del dark, divisor, raw
        before = [sha(p) for p in pair]
        csv = subprocess.check_output([cli, 'registration', 'similarity', *pair], cwd=root)
        assert csv.splitlines()[2].startswith(b'2,matched,')
        subprocess.run([cli, 'stack', 'mean', root/'pair.fit', '--similarity', *pair], check=True, cwd=root)
        expected = sha(root/'pair.fit')
        stack_latency.build(root/'mac', reader.ROOT, False)
        result = dict(pair=expected)
        for layout in ('compact', 'standard'):
            result[layout] = stack_latency.trial(root/'mac', pair, '--'+layout,
                                                 expected=expected, dslr=True)
        assert [sha(p) for p in pair] == before
        output.write_text(json.dumps(result, indent=2)+'\n')


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for name in ('cli', 'raw', 'out'):
        arg.add_argument(name, type=Path)
    arg.add_argument('--split', choices=['development', 'validation', 'combined'], default='development')
    arg.add_argument('--mac', action='store_true', help='Check first and last calibrated lights in two Mac layouts')
    args = arg.parse_args()
    cli, raw, root = args.cli.resolve(), args.raw.resolve(), args.out.resolve()
    m17.originals(raw)
    inputs = m17.choose(args.split)
    roles = ''.join(k[0].upper() * len(v) for k, v in inputs.items())
    src = [raw/name for group in inputs.values() for name in group]
    trim = root/'trim'
    files = [trim/(p.stem + '.fits') for p in src]
    root.mkdir()
    trim.mkdir()
    try:
        version = sha(cli)
        m17.run(root, 'batch', [cli, 'batch', trim, '{name}.fits', 'trimsec', '--', *src])
        report, output = root/'registration.csv', root/'color.fit'
        start = time.monotonic()
        r = subprocess.run([cli, 'registration', 'similarity', '--roles=' + roles, *files],
                           cwd=root, capture_output=True, timeout=600)
        print('Report seconds', round(time.monotonic() - start, 3), flush=True)
        r.check_returncode()
        report.write_bytes(r.stdout)
        read_report(report, len(inputs['light']))
        m17.run(root, 'stack', [cli, 'calibrate', roles, 'mean', output, '--similarity', *files])
        m17.run(root, 'reopen', [cli, 'info', output])
        result = check(raw, trim, inputs, report, output)
        assert version == sha(cli)
        result.update(cli=version, split=args.split)
        (root/'check.json').write_text(json.dumps(result, indent=2)+'\n')
        print(result)
        assert all(not c['over_one'] for c in result['channels'].values())
        if args.mac:
            mac_pair(cli, raw_crops(raw, trim, inputs), root/'mac.json')
    finally:
        m17.originals(raw)


if __name__ == '__main__':
    main()
