"""Reproduce the public CCD calibration and recovery experiment on macOS."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from astropy.io import fits
import numpy as np


def main(raw, out):
    if not __debug__:
        raise RuntimeError("Enable assertions for this test")
    rows = json.loads((Path(__file__).resolve().parents[1] / 'tracking/holomon.json').read_text())
    groups = {role: [] for role in ['Light Frame', 'Bias Frame', 'Dark Frame', 'Flat Field']}
    for name, digest, role, stamp, night, seconds in rows:
        path = raw / name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, name
        if role != 'Light Frame' or seconds == 60:
            groups[role].append(path)
    lights, biases, darks, flats = groups.values()
    assert list(map(len, groups.values())) == [353, 5, 5, 5]
    files = lights + biases + darks + flats
    roles = 'L' * len(lights) + 'BBBBBDDDDDFFFFF'
    out.mkdir()

    def command(name, *options):
        return ['bloodmoon', 'calibrate', roles, 'mean', name, *options, *files]

    def reject(args):
        result = subprocess.run(args, cwd=out, capture_output=True, text=True, timeout=120)
        assert result.returncode == 1 and 'matching source' in result.stderr, result.stderr
        assert not (out / args[4]).exists()

    def run(name, *options):
        start = time.monotonic()
        result = subprocess.run(['/usr/bin/time', '-l', *command(name, *options)],
                                cwd=out, capture_output=True, text=True, timeout=300)
        result.check_returncode()
        print(name, round(time.monotonic() - start, 3), 'seconds', result.stderr.splitlines()[:2])

    reject(command('bad.fit', '--masters=median:median:median:night'))
    run('clean.fit')
    checkpoint = '--checkpoint=night.bmresume'
    with subprocess.Popen(command('interrupted.fit', checkpoint), cwd=out) as job:
        try:
            deadline = time.monotonic() + 120
            while job.poll() is None and not (out / 'night.bmresume.tile.0').exists():
                if time.monotonic() > deadline:
                    raise TimeoutError('First tile did not arrive')
                time.sleep(.01)
            assert job.poll() is None
            job.terminate()
            assert job.wait(timeout=10) < 0 and not (out / 'interrupted.fit').exists()
        finally:
            if job.poll() is None:
                job.kill()
    print('Tiles before restart', len(list(out.glob('*.tile.*'))))
    stale = command('stale.fit', checkpoint)
    stale[-1], stale[-2] = stale[-2], stale[-1]
    reject(stale)
    run('resumed.fit', checkpoint)
    clean = (out / 'clean.fit').read_bytes()
    assert clean == (out / 'resumed.fit').read_bytes()
    print('Checkpoint bytes', sum(x.stat().st_size for x in out.glob('night.*')))

    def master(paths):
        return np.median(np.stack([fits.getdata(x).astype('f4') for x in paths]), axis=0)

    flat = master(flats) - master(biases)
    divisor = (flat.astype('f8') / flat.mean(dtype='f8')).astype('f4')
    dark = master(darks)
    total = np.zeros_like(divisor, dtype='f8')
    for light in lights:
        total += (fits.getdata(light).astype('f4') - dark) / divisor
    expected = (total / len(lights)).astype('f4')
    actual = fits.getdata(out / 'clean.fit')
    print('Maximum error', abs(expected - actual).max(), 'SHA-256', hashlib.sha256(clean).hexdigest())
    np.testing.assert_array_equal(expected, actual)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit('Usage: python3 tests/holomon.py RAW_DIRECTORY NEW_OUTPUT_DIRECTORY')
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
