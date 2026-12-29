"""Measure real FITS scaling, check the weighted reference, and test restart."""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import re
import statistics
import subprocess
import tempfile
import time

from astropy.io import fits
import numpy as np

from reader import ROOT
from stack_latency import digest


def inputs(raw):
    rows = json.loads((ROOT/'tracking/holomon.json').read_text())
    groups = defaultdict(list)
    for name, sha, role, stamp, _, seconds in rows:
        path = raw/name
        assert digest(path) == sha
        if role != 'Light Frame' or seconds == 60:
            groups[role].append((stamp, path))
    lights = sorted(groups['Light Frame'])
    at = next(i for i, (stamp, _) in enumerate(lights) if stamp.startswith('2017-10-13'))
    assert at >= 50 and at+50 <= len(lights)
    masters = [p for role in ('Bias Frame', 'Dark Frame', 'Flat Field') for _, p in groups[role]]
    assert len(lights) == 353 and len(masters) == 15
    return [p for _, p in lights[at-50:at+50]], masters


def arguments(cli, lights, masters=(), extras=()):
    if masters:
        return [cli, 'calibrate', 'L'*len(lights)+'BBBBBDDDDDFFFFF', 'weighted', 'out.fit', *extras, *lights, *masters]
    return [cli, 'stack', 'weighted', 'out.fit', *extras, *lights]


def run(folder, cmd, error=None):
    before = time.monotonic()
    p = subprocess.run(['/usr/bin/time', '-l', *cmd], cwd=folder, capture_output=True, timeout=300)
    elapsed = time.monotonic()-before
    dest = folder/'out.fit'
    if error is not None:
        assert p.returncode == 1 and not dest.exists() and error in p.stderr, p.stderr[:180]
        return
    assert p.returncode == 0, p.stderr[:180]
    rss = int(re.search(rb'(\d+)\s+maximum resident set size', p.stderr)[1])
    summary = elapsed, rss, digest(dest)
    dest.unlink()
    return summary


def reference(data):
    # Reconstruct the histogram median from the upper middle ordered bin.
    # Noise uses a separate exact median of sampled neighboring differences.
    size, channels, height, width = data.shape
    n = height*width
    levels = np.empty((size, channels))
    scales = np.empty_like(levels)
    for k in range(size):
        for c in range(channels):
            pixels = data[k, c].ravel()
            lo, hi = pixels.min(), pixels.max()
            levels[k, c] = lo
            if hi > lo:
                bins = np.floor((pixels-lo)/(hi-lo)*np.float32(65535)+np.float32(.5))
                rank = np.partition(bins, n//2)[n//2]
                levels[k, c] = lo+(hi-lo)*rank/np.float32(65535)
            i = np.arange(1, n, 1+n//65536)
            other = i-np.where(i%width == 0, width, 1)
            differences = abs(pixels[i].astype('f8')-pixels[other].astype('f8'))
            scales[k, c] = np.median(differences) if i.size else 0
    nonzero = scales[scales > 0]
    typical = np.median(nonzero) if nonzero.size else 1.0
    weights = 1.0/np.square(np.where(scales == 0, typical, np.maximum(scales, typical*.1)))
    numerator = np.zeros_like(data[0], dtype='f8')
    for k in range(size):
        numerator += (data[k]-levels[k, :, None, None])*weights[k, :, None, None]
    return (levels[0, :, None, None]+numerator/weights.sum(axis=0)[:, None, None]).astype('f4')


def synthetic(cli, folder):
    rng = np.random.default_rng(79104)
    for h, w, channels in [(7, 11, 1), (255, 257, 3), (385, 367, 3)]:
        data = rng.standard_normal((6, channels, h, w), dtype='f4')
        data *= np.array([3, .01, 0, 1, 7, 1], dtype='f4')[:, None, None, None]
        data += np.arange(6*channels, dtype='f4').reshape(6, channels, 1, 1)*7-15
        data[[0, 1, 3, 4, 5], :, 2, 3] += 100.0
        paths = []
        for i, sample in enumerate(data):
            p = folder/f'synthetic-{channels}-{w}-{i}.fit'
            fits.writeto(p, sample if channels > 1 else sample[0])
            paths.append(p)
        expected = reference(data)
        assert expected.min() < 0 and expected.max() > 1
        subprocess.run(arguments(cli, paths), cwd=folder, timeout=60, check=True, capture_output=True)
        out = folder/'out.fit'
        actual = fits.getdata(out).astype('f4').reshape(expected.shape)
        np.testing.assert_array_max_ulp(actual, expected, maxulp=1)
        print('independent', w, h, channels, 'max abs', float(np.max(np.abs(actual-expected))))
        out.unlink()
        # A nonempty recipe must still calibrate its sky on the cropped field.
        (folder/'crop.txt').write_text(f'crop=1,2,{w-2},{h-3}\n')
        subprocess.run(arguments(cli, paths, extras=['@crop.txt']), cwd=folder, timeout=60, check=True, capture_output=True)
        cropped = reference(data[:, :, 2:-1, 1:-1].copy())
        actual = fits.getdata(out).astype('f4').reshape(cropped.shape)
        np.testing.assert_array_max_ulp(actual, cropped, maxulp=1)
        out.unlink()


def restart(cli, folder, lights, masters):
    # Break only a temporary copy. Keep the order identical for the clean comparison.
    copy = folder/'copy.fit'
    copy.write_bytes(lights[0].read_bytes())
    staged = [copy, *lights[1:]]
    target = folder/'out.fit'
    chk = 'night.bmresume'
    todo = arguments(cli, staged, masters, ['--checkpoint='+chk])
    expected = run(folder, arguments(cli, lights, masters))[2]
    mismatch = b'matching source'
    for k in (0, 4):
        tile = folder/f'{chk}.tile.{k*131072}'
        assert not tile.exists()
        with subprocess.Popen(todo, cwd=folder, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) as child:
            try:
                stop = time.monotonic()+120
                while child.poll() is None and not tile.exists():
                    if time.monotonic() > stop:
                        raise TimeoutError('No weighted tile')
                    time.sleep(.002)
                assert child.poll() is None, child.stderr.read()[:180]
                child.terminate()
                assert child.wait(timeout=10) < 0 and not target.exists()
            finally:
                if child.poll() is None:
                    child.kill()
        print('Interrupted after', len(list(folder.glob(chk+'.tile.*'))), 'published tiles')
    swapped = todo.copy()
    swapped[-2], swapped[-1] = swapped[-1], swapped[-2]
    run(folder, swapped, mismatch)
    swapped = todo.copy()
    swapped[3] = 'mean'
    run(folder, swapped, mismatch)

    def damaged(file):
        data = bytearray(file.read_bytes())
        stamp = file.stat()
        data[len(data)//2] ^= 1
        file.write_bytes(data)
        os.utime(file, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))

    damaged(copy)
    run(folder, todo, mismatch)
    damaged(copy)
    assert digest(copy) == digest(lights[0])
    damaged(tile)
    run(folder, todo, mismatch)
    damaged(tile)
    assert run(folder, todo)[2] == expected
    assert run(folder, todo)[2] == expected
    target.write_bytes(b'original')
    refuse = subprocess.run(todo, cwd=folder, capture_output=True, timeout=30)
    assert refuse.returncode == 1 and b'Output exists' in refuse.stderr and target.read_bytes() == b'original'
    target.unlink()
    print('Restart and replay', expected, 'storage', sum(p.stat().st_size for p in folder.glob(chk+'*')))
    plain = [cli, 'resume', 'weighted', 'plain.bmresume', 'out.fit', *lights[:3]]
    assert run(folder, plain)[2] == run(folder, arguments(cli, lights[:3]))[2]


def measure(before, after, folder, lights, masters):
    memory = {}
    for count in (10, 100):
        subset = lights[50-count//2:50+count//2]
        order = [('before', before), ('after', after)]
        expected = run(folder, arguments(before, subset, masters))[2]
        assert run(folder, arguments(after, subset, masters))[2] == expected
        results = defaultdict(list)
        for j in range(5):
            for label, cli in order[::1 if j%2 == 0 else -1]:
                seconds, rss, sha = run(folder, arguments(cli, subset, masters))
                assert sha == expected
                results[label].append((seconds, rss))
        print(count, 'lights', len(masters), 'calibration frames, input bytes',
              sum(p.stat().st_size for p in subset+masters), expected)
        for label, timings in results.items():
            wall, rss = zip(*timings)
            print(label, 'wall s median min max', *[round(f(wall), 4) for f in (statistics.median, min, max)],
                  'RSS bytes median min max', *[int(f(rss)) for f in (statistics.median, min, max)])
            memory[label, count] = statistics.median(rss)
            memory[label, count, "max"] = max(rss)
    assert memory['after', 100] < memory['before', 100]
    assert memory['after', 100] < 1.1*memory['after', 10]
    assert memory['after', 100, 'max'] < 1.1*memory['after', 10, 'max']


def main(args):
    with tempfile.TemporaryDirectory(prefix='weighted-night-') as tmp:
        folder = Path(tmp)
        before = args.before.resolve()
        lights, masters = inputs(args.raw.resolve())
        if args.after is None:
            for n in (10, 100):
                group = lights[50-n//2:50+n//2]
                print('baseline', n, run(folder, arguments(before, group, masters)))
            p = subprocess.run([before, "resume", "weighted", "night.bmresume", "out.fit", *lights[:2]],
                               cwd=folder, capture_output=True, timeout=30)
            print('previous checkpoint exit', p.returncode)
            assert p.returncode == 1 and not any(folder.iterdir())
        else:
            after = args.after.resolve()
            synthetic(after, folder)
            if args.reference:
                pinned = [lights[17], *lights[:17], *lights[18:]]
                subprocess.run(arguments(before, pinned, masters), cwd=folder, timeout=300, check=True, capture_output=True)
                output = folder/'out.fit'
                assert digest(output) == 'f4d8a52d0cb8d994220eaba30a182b029eae8f23e6df1bfef3f83078847e3289'
                with args.reference.open('xb') as f:
                    f.write(output.read_bytes())
                output.unlink()
            if not args.restart_only:
                measure(before, after, folder, lights, masters)
            restart(after, folder, lights, masters)
        assert inputs(args.raw.resolve()) == (lights, masters)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('raw', type=Path)
    arg.add_argument('before', type=Path)
    arg.add_argument('after', type=Path, nargs='?')
    arg.add_argument('--restart-only', action='store_true')
    arg.add_argument('--reference', type=Path, help='Write a new reference FITS for the browser comparison')
    args = arg.parse_args()
    if args.after is None and (args.reference or args.restart_only):
        arg.error('Supply both the previous and candidate executables')
    main(args)
