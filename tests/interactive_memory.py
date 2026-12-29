"""Profile the real Stack host at fixed dimensions over one and ten UTC nights."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import statistics
import subprocess

from astropy.io import fits
import numpy as np

from lco import measure
from many_nights import command, digest, prepare, reference
import turns


def oracle(cli, dest, files, truth, mode):
    dest.mkdir()
    subprocess.run([cli, *command(files, mode)], cwd=dest, check=True, timeout=180)
    expected = (truth.mean(axis=0, dtype='f8').astype('f4') if mode == 'mean'
                else reference(truth[:, None])[0])
    path = dest/'out.fit'
    actual = fits.getdata(path)
    assert np.isfinite(actual).all() and (expected < 0).any()
    assert np.array_equal(actual < 0, expected < 0)
    np.testing.assert_array_max_ulp(actual.astype('f4'), expected, maxulp=1)
    return digest(path)


def times(path, mode):
    labels = ['Measuring flats', 'Building masters',
              'Registering light' if mode == 'mean' else 'Measuring sky noise', 'Combining pixels']
    phases = defaultdict(list)
    cancelled, total = [], []
    for line in path.read_text().splitlines():
        label, _, ns = line.rpartition(',')
        if not ns.isdigit():
            continue
        if label == 'Total':
            total.append(int(ns))
        elif label.startswith('Cancel '):
            cancelled.append((label[7:], int(ns)))
        else:
            group = label.split(' · ')[0].split(' frame ')[0].split(' group ')[0]
            if group.startswith('Registering light '):
                group = 'Registering light'
            phases[group].append(int(ns))
    assert len(total) == 1 and total[0] > 0
    assert [label for label, _ in cancelled] == labels
    assert all(len(phases[label]) >= 1 for label in labels)
    turns_ns = {k: [len(v), sorted(v)[math.ceil(.95*len(v))-1], max(v)] for k, v in phases.items()}
    fast = all(0 < ns <= 500_000_000 for _, ns in cancelled)
    fast &= all(0 < p <= 100_000_000 and p <= m <= 500_000_000 for _, p, m in turns_ns.values())
    return dict(total_ns=total[0], turns=turns_ns, cancel_ns=dict(cancelled), latency_pass=fast)


def host(binary, dest, files, mode, size, expected):
    dest.mkdir()
    many = '--many' if len(files) == 50 else '--one-night'
    args = [*files, 'retry', '--headless-render', 'view.png', '--frames', '8192', '--'+size, many]
    if mode == 'mean':
        args.append('--aligned-mean')
    seconds, rss = measure(binary, dest, 'run', args)
    assert (dest/'view.png').stat().st_size and rss > 0
    assert digest(dest/'result.fit') == expected
    return dict(seconds=seconds, rss=rss, **times(dest/'run.log', mode))


def gate(small, large):
    assert len(small) == len(large) == 5
    def ratio(f):
        return f([x['rss'] for x in large])/f([x['rss'] for x in small])
    return dict(median=ratio(statistics.median), maximum=ratio(max),
                responsive=all(x['latency_pass'] for x in small+large))


def passed(result):
    return result['responsive'] and result['median'] < 1.1 and result['maximum'] < 1.1


def controls():
    def samples(*rss):
        return [dict(rss=r, latency_pass=True) for r in rss]
    low = samples(100, 100, 100, 110, 110)
    assert passed(gate(low, samples(109, 109, 109, 120, 120)))
    assert not passed(gate(low, samples(110, 110, 110, 110, 110)))
    assert not passed(gate(low, samples(109, 109, 109, 109, 121)))
    late = samples(100, 100, 100, 100, 100)
    late[2]['latency_pass'] = False
    assert not passed(gate(low, late))


def main(cli, root, pilot):
    controls()
    root.mkdir()
    raw = root/'raw'
    raw.mkdir()
    files, truth = prepare(raw)
    originals = [digest(p) for p in files]
    turns.build(turns.ROOT, root/'code')
    app = root/'code/measure'
    receipt = dict(cli=digest(cli), driver=digest(app), originals=originals,
                   pilot=pilot, expected={}, runs={}, gates={})
    for mode in ('weighted', 'mean'):
        for n in (1, 10):
            key = mode+'-'+str(n)
            receipt['expected'][key] = oracle(cli, root/key, files[:5*n], truth[:2*n], mode)
        for size in ('compact', 'default'):
            name = mode+'-'+size
            runs = receipt['runs'][name] = {'1': [], '10': []}
            for repeat in range(1 if pilot else 6):
                for n in ((1, 10) if repeat % 2 else (10, 1)):
                    print(name, repeat, n, flush=True)
                    dest = root/f'{name}-{repeat}-{n}'
                    row = host(app, dest, files[:5*n], mode, size, receipt['expected'][mode+'-'+str(n)])
                    runs[str(n)].append(row)
                    (dest/'receipt.json').write_text(json.dumps(row, indent=2)+'\n')
            if not pilot:
                verdict = gate(runs['1'][1:], runs['10'][1:])
                receipt['gates'][name] = verdict
                print(name, verdict, flush=True)
    assert originals == [digest(p) for p in files]
    (root/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    assert all(group[0]['latency_pass'] for groups in receipt['runs'].values() for group in groups.values())
    assert all(map(passed, receipt['gates'].values())), receipt['gates']


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli', type=Path)
    arg.add_argument('lab', type=Path)
    arg.add_argument('--pilot', action='store_true', help='run only one warm-up per condition')
    a = arg.parse_args()
    main(a.cli.resolve(), a.lab.resolve(), a.pilot)
