"""Cross-check median calibration on odd and even numbers of inputs."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile
import time

from astropy.io import fits
import numpy as np


def check(cli, root):
    rng = np.random.default_rng(62517)
    cases = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 15, 16, 17, 29, 30, 31, 32, 33,
             47, 63, 64, 65, 101, 128, 129]
    frames = rng.integers(-3000, 3500, (max(cases), 23, 113)).astype('f4')
    frames[:, :, :3] = 25
    indices = np.arange(len(frames))
    frames[:, 0, 3] = indices
    frames[:, 0, 4] = indices[::-1]
    frames[:, 0, 5] = indices % 2
    maximum = np.finfo('f4').max
    frames[:4, 0, 6] = [maximum, maximum, -maximum, -maximum]
    frames[:, 0, 7] = np.nextafter(np.float32(0), np.float32(1))*indices
    frames[:, 0, 8] = np.nextafter(np.float32(0), np.float32(-1))*indices
    frames[:, :, 12:43] *= np.float32(0.00317)
    fits.writeto(root/'light.fit', np.zeros(frames.shape[1:], 'f4'))
    paths = []
    for i, frame in enumerate(frames):
        paths.append(f'b{i}.fit')
        fits.writeto(root/paths[-1], frame)
    for count in cases:
        out = root/f'master-{count}.fit'
        args = [cli, 'calibrate', 'LL'+'B'*count, 'mean', out, 'light.fit', 'light.fit', *paths[:count]]
        subprocess.run(args, cwd=root, capture_output=True, check=True, timeout=60)
        reference = -np.median(frames[:count].astype('f8'), axis=0).astype('f4')
        np.testing.assert_array_equal(fits.getdata(out), reference)
    print('Exact NumPy median', len(cases), 'counts including extremes, ties and fractional input')


def benchmark(cli, night, root):
    files = sorted(night.glob('*.fits'))
    assert len(files) == 53
    roles = {'EXPOSE': 'L', 'SKYFLAT': 'F', 'BIAS': 'B', 'DARK': 'D'}
    groups = {key: [] for key in roles.values()}
    names = []
    keys = ''
    for f in files:
        key = roles[fits.getheader(f)['OBSTYPE']]
        keys += key
        dest = root/f.name
        # The crop has its own normalization, independent of the full flat.
        data = fits.getdata(f, memmap=True)[:128]
        groups[key].append(data)
        fits.writeto(dest, data)
        names.append(dest)

    def median(key):
        return np.median(np.stack(groups[key]), axis=0, overwrite_input=True).astype('f4')

    flat = median('F') - median('B')
    assert np.all(flat > 0)
    divisor = (flat.astype('f8') / flat.mean(dtype='f8')).astype('f4')
    dark = median('D')
    total = np.zeros_like(flat, dtype='f8')
    for light in groups['L']:
        total += (light - dark) / divisor
    expected = (total / len(groups['L'])).astype('f4')
    for i in range(4):
        out = root/f'mean-{i}.fit'
        start = time.monotonic()
        subprocess.run([cli, 'calibrate', keys, 'mean', out, *names], cwd=root,
                       check=True, capture_output=True, timeout=300)
        elapsed = time.monotonic() - start
        np.testing.assert_array_equal(fits.getdata(out), expected)
        assert out.read_bytes() == (root/'mean-0.fit').read_bytes()
        print(i, round(elapsed, 4), hashlib.sha256(out.read_bytes()).hexdigest())


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cli', type=Path)
    parser.add_argument('development_trim', type=Path, nargs='?')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        check(args.cli.resolve(), Path(work))
        if args.development_trim:
            benchmark(args.cli.resolve(), args.development_trim.resolve(), Path(work))
