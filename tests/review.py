"""Time the two installed-quality CLI builds on the same verified public night."""
import hashlib
import json
from pathlib import Path
import re
import statistics
import subprocess
import sys
import time


def compare(directory, baseline, candidate):
    root = Path(__file__).resolve().parents[1]
    manifest = json.loads((root / 'tracking/holomon.json').read_text())
    files = []
    for name, digest, *_ in sorted(manifest):
        path = directory / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Source differs from manifest: {name}')
        files.append(path)
    if len(files) != 420:
        raise ValueError('Expected all 420 frames')
    commands = [baseline.resolve(), candidate.resolve()]
    for cli in commands:
        subprocess.run([cli, '--version'], check=True)
    results = [[], []]
    expected = None
    for i in range(6):
        for k in ([0, 1] if i % 2 == 0 else [1, 0]):
            start = time.monotonic()
            run = subprocess.run(['/usr/bin/time', '-l', commands[k], 'quality', *files],
                                 capture_output=True, check=True, timeout=300)
            elapsed = time.monotonic() - start
            rss = int(re.search(rb'(\d+)\s+maximum resident', run.stderr)[1])
            if expected is None:
                expected = run.stdout
                print('CSV SHA-256', hashlib.sha256(expected).hexdigest())
            if run.stdout != expected or len(run.stdout.splitlines()) != 421:
                raise ValueError('Quality metrics or count changed')
            print('round', i, 'build', k, round(elapsed, 6), rss, flush=True)
            if i:
                results[k].append((elapsed, rss))
    for group in results:
        times, peaks = zip(*group)
        print('seconds median', statistics.median(times), 'range', min(times), max(times),
              'RSS bytes median', statistics.median(peaks))


if __name__ == '__main__':
    compare(*(Path(p) for p in sys.argv[1:]))
