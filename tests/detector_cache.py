"""Paired warm M17 runs and desktop interruption during detector projection."""
import argparse
import json
from pathlib import Path
import re
from statistics import median
import subprocess
import tempfile

import m17
import dslr_registration as study
import reader
import stack_latency
from dslr import sha


def run(cli, root, label, groups, dest):
    roles = ''.join(k[0].upper()*len(v) for k, v in groups.items())
    paths = [p for group in groups.values() for p in group]
    elapsed = m17.run(root, label, [cli, 'calibrate', roles, 'mean', dest, '--similarity', *paths])
    text = (root/(label+'.log')).read_bytes()
    rss = int(re.search(rb'(\d+)\s+maximum resident set size', text)[1])
    return dict(seconds=elapsed, peak_bytes=rss, sha256=sha(dest), bytes=dest.stat().st_size)


def desktop(cli, groups, root):
    test = dict(light=[groups['light'][0], groups['light'][-1]],
                bias=groups['bias'], dark=groups['dark'], flat=groups['flat'])
    paths = [p for group in test.values() for p in group]
    assert len(paths) == 24
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        pixels = run(cli, root, 'pair', test, folder/'pair.fit')
        stack_latency.build(folder/'native', reader.ROOT, False)
        result = dict(pair=pixels)
        for size in ('compact', 'standard'):
            result[size] = stack_latency.trial(folder/'native', paths, '--'+size,
                                              expected=pixels['sha256'], dslr=True, calibrated=True)
            (root/'desktop.json').write_text(json.dumps(result, indent=2)+'\n')


def paired(cli, prior, groups, root, report, reference):
    versions = {k: sha(v) for k, v in [('prior', prior), ('current', cli)]}
    expected = sha(reference)
    assert versions['prior'] != versions['current']
    roles = ''.join(k[0].upper()*len(v) for k, v in groups.items())
    paths = [p for group in groups.values() for p in group]
    assert len(paths) == 38
    rows = []
    summary = dict(binaries=versions, report=sha(report), expected=expected, trials=rows)
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        for binary in (prior, cli):
            check = subprocess.run([binary, 'registration', 'similarity', '--roles='+roles, *paths],
                                   cwd=folder, capture_output=True, timeout=600)
            check.check_returncode()
            assert check.stdout == report.read_bytes()
        print('Both reports matched', summary['report'], flush=True)
        for i in range(3):
            order = [('prior', prior), ('current', cli)]
            if i % 2:
                order.reverse()
            for name, binary in order:
                dest = folder/'color.fit'
                values = run(binary, root, name+str(i), groups, dest)
                rows.append(dict(build=name, pair=i+1, **values))
                (root/'pairs.json').write_text(json.dumps(summary, indent=2)+'\n')
                assert values['sha256'] == expected and values['bytes'] == reference.stat().st_size
                subprocess.run([binary, 'info', dest], capture_output=True, check=True, timeout=60, cwd=folder)
                dest.unlink()
    for key in ('seconds', 'peak_bytes'):
        series = {build: [r[key] for r in rows if r['build'] == build] for build in versions}
        for build, values in series.items():
            print(key, build, median(values), min(values), max(values))
        ratio = median(series['current']) / median(series['prior'])
        print(key, 'ratio', ratio)
        if key == 'seconds':
            assert ratio <= .70
        else:
            assert ratio < 1.10
    assert versions['prior'] == sha(prior) and versions['current'] == sha(cli)


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for key in ('cli', 'raw', 'trim', 'out'):
        arg.add_argument(key, type=Path)
    arg.add_argument('--compare', type=Path, help='Prior CLI, with --report and --reference')
    arg.add_argument('--report', type=Path)
    arg.add_argument('--reference', type=Path)
    arg.add_argument('--desktop', action='store_true')
    a = arg.parse_args()
    if not (a.compare and a.report and a.reference) and not a.desktop:
        arg.error('Use --desktop or all three comparison options')
    cli, raw, trim, root = a.cli.resolve(), a.raw.resolve(), a.trim.resolve(), a.out.resolve()
    root.mkdir()
    m17.originals(raw)
    groups = study.raw_crops(raw, trim, m17.choose('development'))
    before = {p: sha(p) for paths in groups.values() for p in paths}
    try:
        if a.compare:
            paired(cli, a.compare.resolve(), groups, root, a.report.resolve(), a.reference.resolve())
        if a.desktop:
            desktop(cli, groups, root)
    finally:
        assert before == {p: sha(p) for p in before}
        m17.originals(raw)


if __name__ == '__main__':
    main()
