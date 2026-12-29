"""Exercise the Holomon night through Mac input, read and stack queues.

Requires the read-only public FITS listed in tracking/holomon.json and an
Apple silicon desktop for the offscreen Metal renderer. No app is activated.
"""
from collections import defaultdict
import argparse
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile

from stack_latency import build, digest

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = 'd84d3870b1cef1672c4a8f951f79e8e94aadb9a70b8ee13c80b51392986db39e'


def roster(folder):
    files = []
    for name, sha, *_ in json.loads((ROOT/'tracking/holomon.json').read_text()):
        src = folder/name
        assert digest(src) == sha
        files.append(src)
    assert len(files) == 420
    return files


def summarize(path, result):
    times = defaultdict(list)
    text = path.read_text(errors='replace')
    for label, ns in re.findall(r'^([A-Za-z]+),([0-9]+)$', text, re.MULTILINE):
        if label == 'Transitions':
            continue
        times[label].append(int(ns)/1e6)
    for k, values in times.items():
        p95 = sorted(values)[math.ceil(.95*len(values))-1]
        print(k, len(values), 'p95', round(p95, 3), 'max', round(max(values), 3), 'ms')
    print('Peak RSS', re.search(r'(\d+)\s+maximum resident set size', text)[1], 'bytes')
    assert digest(result) == EXPECTED
    assert len(times['Browse']) == len(times['Preview']) == 419
    assert len(times['Toggle']) == 42 and len(times['Duration']) == 3
    for k in ('Import', 'First', 'Review', 'Pause', 'Resume', 'Cancel', 'Quiescent', 'FailedRow', 'Stack'):
        assert len(times[k]) == 1, k
    assert len(times['Paint']) >= 352 and len(times['Registration']) >= 351
    for k in ('Browse', 'Preview', 'Toggle', 'Duration', 'Paint', 'Resume'):
        assert sorted(times[k])[math.ceil(.95*len(times[k]))-1] <= 100, k
    for k in ('Pause', 'Cancel', 'Quiescent'):
        assert max(times[k]) <= 500, k


def trial(binary, paths, folder, flag):
    print(flag, flush=True)
    with tempfile.TemporaryDirectory(prefix='night-run-', dir=folder.parent) as tmp:
        tmp = Path(tmp)
        with folder.open('x') as log:
            run = subprocess.run(['/usr/bin/time', '-l', binary, *paths,
                                  '--headless-render', 'view.png', '--frames', '10000', flag],
                                 cwd=tmp, env={**os.environ, 'HOME': str(tmp)},
                                 timeout=390, stdout=log, stderr=subprocess.STDOUT)
        run.check_returncode()
        summarize(folder, tmp/'result.fit')


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('raw', type=Path)
    arg.add_argument('out', type=Path)
    arg.add_argument('--trials', type=int, default=1)
    args = arg.parse_args()
    if args.trials < 1:
        arg.error('Use at least one pair')
    root = args.raw.resolve(strict=True)
    out = args.out.resolve()
    out.mkdir(exist_ok=False)
    sources = roster(root)
    with tempfile.TemporaryDirectory(prefix='night-build-', dir=out) as stage:
        project = Path(stage)/'app'
        build(project, ROOT, False, 'full_night.blood.in')
        for n in range(args.trials):
            for flag in ['--compact', '--default'][::1 if n%2 == 0 else -1]:
                trial(project/'sample', sources, out/f'{n}{flag}.log', flag)
    assert sources == roster(root)


if __name__ == '__main__':
    main()
