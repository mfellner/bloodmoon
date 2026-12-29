"""Measure job turns on either side of midnight in the Holomon data set."""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import shutil
import statistics
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def inputs(raw):
    rows = json.loads((ROOT / 'tracking/holomon.json').read_text())
    lights = [r for r in rows if r[2] == 'Light Frame' and r[-1] == 60]
    split = next(i for i, row in enumerate(lights) if row[3].startswith('2017-10-13'))
    group = lights[split-8:split+8] + [r for r in rows if r[2] != 'Light Frame']
    assert len(group) == 31
    for name, digest, *_ in group:
        path = raw / name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
        yield path


def build(source, root):
    root.mkdir()
    for file in ('package.blood', 'package.lock'):
        shutil.copyfile(source / file, root / file)
    shutil.copytree(source / 'src', root / 'src')
    main = root / 'src/main.blood'
    main.write_text(main.read_text().split('pub fn main()')[0])
    driver = (ROOT / 'tests/turns.blood.in').read_text()
    if not (root/'src/output.blood').exists():
        driver = driver.replace('FilePublication, ', '')
    if 'fn stack_turn(' not in (root / 'src/jobs.blood').read_text():
        driver = driver.replace('stack_turn(mut s)', 'tick_stack(mut s)')
    (root / 'src/turns.blood').write_text(driver)
    subprocess.run(['blood', 'pkg', 'fetch'], cwd=root, check=True)
    subprocess.run(['blood', 'build', '-o', 'measure'], cwd=root, check=True)


def trial(binary, paths, name, size):
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        extra = ['--many'] if len(paths)==50 else []
        proc = subprocess.run([binary, *paths, name, '--headless-render', root/'view.png', '--frames', '2048', size, *extra], cwd=root,
                              stdout=subprocess.PIPE, text=True, timeout=300, check=True)
        timing = defaultdict(list)
        for line in proc.stdout.splitlines():
            if line.startswith("Profile "):
                print(name, line)
            label, _, ns = line.rpartition(',')
            if not ns.isdigit() or not label:
                continue
            label = label.split(' · ')[0].split(' light ')[0].split(' frame ')[0].split(' group ')[0]
            timing[label].append(int(ns)/1e6)
        assert len(timing["Total"]) == 1 and len(timing["Reading"]) == len(paths)
        for label, values in timing.items():
            p95 = sorted(values)[math.ceil(len(values)*0.95)-1]
            print(name, label, len(values), 'p95', round(p95, 2), 'max', round(max(values), 2), 'ms')
        digest = hashlib.sha256((root / 'result.fit').read_bytes()).hexdigest()
        print(name, digest)
        if name != 'baseline':
            for key in ('Measuring flats', 'Building masters', 'Measuring sky noise', 'Combining pixels'):
                assert len(timing[key]) > 1
                if name == 'retry':
                    assert len(timing['Cancel '+key]) == 1
            for key, values in timing.items():
                if key == "Total":
                    continue
                assert max(values) <= 500
                if not key.startswith('Cancel '):
                    assert sorted(values)[math.ceil(len(values)*0.95)-1] <= 100
        return digest, timing


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', type=Path)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--compact', action='store_true')
    parser.add_argument('--pairs', type=int, default=1)
    parser.add_argument('--renders', type=Path, help='Save matched weighted review views in a new directory instead of timing')
    args = parser.parse_args()
    if args.pairs < 1:
        parser.error('pairs must be positive')
    size = '--compact' if args.compact else '--default'
    paths = list(inputs(args.raw.resolve()))
    with tempfile.TemporaryDirectory() as tmp:
        binaries = {}
        if args.baseline:
            binaries['baseline'] = args.baseline.resolve()
        binaries['current'] = ROOT
        for name, source in binaries.items():
            build(source, Path(tmp) / name)
        if args.renders:
            renders = args.renders.resolve()
            renders.mkdir()
            for name in binaries:
                for screen in ['compact', 'default']:
                    image = renders/f'{name}-{screen}.png'
                    subprocess.run([Path(tmp)/name/'measure', *paths, 'render', '--headless-render', image,
                                    '--frames', '1', '--'+screen], cwd=tmp, timeout=30, check=True)
                    assert image.stat().st_size > 10000
            raise SystemExit(0)
        results = {name: [] for name in binaries}
        digests = set()
        for pair in range(-1 if args.pairs > 1 else 0, args.pairs):
            print('Warmup' if pair == -1 else f'Pair {pair+1}')
            for name in list(binaries)[::1 if pair % 2 == 0 else -1]:
                digest, timing = trial(Path(tmp)/name/'measure', paths, name, size)
                digests.add(digest)
                if pair >= 0:
                    results[name].append(timing)
        # Keep the four cancelled jobs out of the elapsed-time comparison.
        for _ in range(args.pairs):
            digest, timing = trial(Path(tmp)/'current'/'measure', paths, 'retry', size)
            digests.add(digest)
            results.setdefault('retry', []).append(timing)
        assert len(digests) == 1
        for name, trials in results.items():
            totals = [t['Total'][0] for t in trials]
            print(name, 'elapsed ms min, median, max', min(totals), statistics.median(totals), max(totals))
            for key in trials[0]:
                if key != 'Total':
                    print(name, 'worst ms', key, max(max(t[key]) for t in trials))
    assert paths == list(inputs(args.raw.resolve()))
