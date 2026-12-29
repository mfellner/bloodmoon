"""Compare complete quality CSVs and measure a dense, tied peak stress case."""
import argparse
import json
from pathlib import Path
import re
import statistics
import subprocess
import tempfile
import time

from astropy.io import fits
import numpy as np

from reader import ROOT, verify
from stack_latency import digest


def measure(cli, inputs, folder):
    start = time.monotonic()
    p = subprocess.run(['/usr/bin/time', '-l', cli, 'quality', *inputs], cwd=folder,
                       capture_output=True, timeout=220, check=True)
    elapsed = time.monotonic()-start
    peak = int(re.search(rb'(\d+)\s+maximum resident set size', p.stderr)[1])
    return p.stdout, elapsed, peak


def compare(group, before, after, inputs, folder, count):
    expected = measure(before, inputs, folder)[0]
    assert len(expected.splitlines()) == len(inputs)+1
    assert measure(after, inputs, folder)[0] == expected
    samples = {'previous': [], 'current': []}
    order = [('previous', before), ('current', after)]
    for i in range(count):
        for label, cli in order[::1 if i%2 == 0 else -1]:
            result, elapsed, rss = measure(cli, inputs, folder)
            assert result == expected
            samples[label].append((elapsed, rss))
    print(group, 'identical CSV', len(inputs), 'inputs', count, 'pairs')
    for label, runs in samples.items():
        seconds, memory = zip(*runs)
        print(label, 'wall s median min max', *[round(f(seconds), 5) for f in (statistics.median, min, max)],
              'peak RSS bytes median min max', *[int(f(memory)) for f in (statistics.median, min, max)])
    if group == 'dense':
        assert expected.splitlines()[1].split(b',')[1] == b'750000.0'
        assert statistics.median(x[1] for x in samples['current']) < statistics.median(x[1] for x in samples['previous'])


def main(args):
    with tempfile.TemporaryDirectory(prefix='peak-budget-') as tmp:
        folder = Path(tmp)
        dense = np.zeros((3000, 4000), dtype='f4')
        dense[1::4, 1::4] = 100
        fits.writeto(folder/'impulses.fit', dense)
        rng = np.random.default_rng(108)
        dense[1::4, 1::4] = rng.integers(10, 21, size=(750, 1000))
        fits.writeto(folder/'varied.fit', dense)
        before, after = args.before.resolve(), args.after.resolve()
        compare('dense', before, after, [folder/'impulses.fit', folder/'varied.fit'], folder, 5)
        lco = verify(args.lco.resolve())
        fits.writeto(folder/'source.fit', fits.getdata(lco[0]).astype('f4'))
        compare('61 MP', before, after, [folder/'source.fit'], folder, 5)
        paths = []
        manifest = json.loads((ROOT/'tracking/holomon.json').read_text())
        for name, sha, *_ in manifest:
            f = args.raw.resolve()/name
            assert digest(f) == sha
            paths.append(f)
        assert len(paths) == 420
        compare('Holomon', before, after, paths, folder, 5)
        for f, row in zip(paths, manifest):
            assert digest(f) == row[1]
        assert verify(args.lco.resolve()) == lco


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for key in ['lco', 'raw', 'before', 'after']:
        arg.add_argument(key, type=Path)
    main(arg.parse_args())
