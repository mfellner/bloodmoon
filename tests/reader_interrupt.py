"""Interrupt the native reader on the same plain FITS at three fixed times."""
import argparse
from collections import defaultdict
import math
from pathlib import Path
import statistics
import subprocess
import tempfile

from astropy.io import fits
import numpy as np

from reader import ROOT, verify
from stack_latency import build, digest


def trial(root, image, fixtures, current):
    lines = subprocess.run([root/'sample', image, *fixtures], cwd=root, text=True, timeout=100,
                           capture_output=True, check=True).stdout.splitlines()
    alias = [s for s in lines if s.startswith('Interrupted,')]
    print('stopped with plain suffix', alias)
    if current:
        assert alias == ['Interrupted,1']
    metrics = [s for s in lines if s.startswith('Metrics,')]
    assert len(metrics) == 1
    times = defaultdict(list)
    completed = 0
    for line in lines:
        if line.startswith(('Quality,', 'Preview,')):
            kind, delay, ns, published = line.split(',')
            times[kind, int(delay)].append(int(ns)/1e6)
            completed += int(published)
    print('current' if current else 'previous', 'nonempty worker replies', completed)
    all_ms = []
    for kind in ('Quality', 'Preview'):
        for delay in (40, 125, 190):
            values = times[kind, delay]
            assert len(values) == 5
            print(kind, delay, 'ms after enqueue, stop to idle median max ms',
                  round(statistics.median(values), 3), round(max(values), 3))
            all_ms.extend(values)
    p95 = sorted(all_ms)[math.ceil(.95*len(all_ms))-1]
    print('stop to idle p95 max ms', round(p95, 3), round(max(all_ms), 3))
    if current:
        assert completed == 0 and p95 <= 100 and max(all_ms) <= 500
    return metrics, p95


def main(args):
    originals = verify(args.raw.resolve())
    with tempfile.TemporaryDirectory(prefix='cancel-reader-') as tmp:
        folder = Path(tmp)
        image = folder/'plain.fits'
        fits.writeto(image, fits.getdata(originals[0]).astype('f4'))
        # The suffix must not determine interruption or validation. Force a
        # row-table overlap at the 64-row boundary and a short last block.
        samples = np.broadcast_to(np.arange(256, dtype='i2')[:, None], (256, 150)).copy()
        packed, alias = folder/'source.fits.fz', folder/'alias.fits'
        fits.CompImageHDU(samples, compression_type='RICE_1').writeto(packed)
        alias.write_bytes(packed.read_bytes())
        np.testing.assert_array_equal(fits.getdata(alias), samples)
        with fits.open(packed, disable_image_compression=True) as hdus:
            table = hdus[1].fileinfo()['datLoc']
        corrupt = bytearray(alias.read_bytes())
        at = table + 8*64
        corrupt[at:at+8] = corrupt[at-8:at]
        bad = [folder/k for k in ('overlap.fit', 'short.fit', 'bad.fz', 'notfinite.fits')]
        bad[0].write_bytes(corrupt)
        bad[1].write_bytes(alias.read_bytes()[:-1])
        bad[2].write_bytes(b'SIMPLE')
        fits.writeto(bad[3], np.array([[1.0, np.nan]], dtype='f4'))
        fixtures = [alias, packed, *bad]
        hashes = [digest(p) for p in fixtures]
        checksum = digest(image)
        old, new = folder/'previous', folder/'current'
        for root, source in [(old, args.baseline.resolve()), (new, ROOT)]:
            build(root, source, False, 'reader_interrupt.blood.in')
        expected, previous = trial(old, image, fixtures, False)
        actual, current = trial(new, image, fixtures, True)
        assert [digest(p) for p in fixtures] == hashes
        assert current < previous
        assert actual == expected and digest(image) == checksum
    assert verify(args.raw.resolve()) == originals


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('raw', type=Path)
    arg.add_argument('--baseline', type=Path, required=True)
    main(arg.parse_args())
