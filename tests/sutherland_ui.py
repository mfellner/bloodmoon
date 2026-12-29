"""Run live code with a headless Mac host on the Sutherland role roster."""
import argparse
from collections import defaultdict
import math
from pathlib import Path
import shutil
import subprocess
import tempfile

from sutherland import ROOT, CHOICE, inventory, selection, check_roster, sha256


def build(root, source=ROOT, template='sutherland_ui.blood.in'):
    root.mkdir()
    for name in ('package.blood', 'package.lock'):
        shutil.copyfile(source/name, root/name)
    shutil.copytree(source/'src', root/'src')
    main = root/'src/main.blood'
    main.write_text(main.read_text().split('pub fn main()')[0])
    shutil.copyfile(ROOT/'tests'/template, root/'src/trial.blood')
    subprocess.run(['blood','pkg','fetch'], cwd=root, check=True)
    subprocess.run(['blood','build','-o','trial'], cwd=root, check=True)


def host(binary, paths, roles, count, folder, compact, mode, expected=None, *, m83=False):
    folder.mkdir()
    size = '--compact' if compact else '--default'
    args = [binary, str(count), roles, mode, *paths,
            '--headless-render', 'view.png', '--frames', '32768' if m83 else '8192', size]
    if m83:
        args.append('--m83')
    with (folder/'trial.log').open('x') as out:
        subprocess.run(args, cwd=folder, timeout=1200 if m83 else 600, stdout=out, check=True)
    if mode in ('quality', 'frames'):
        assert (folder/'view.png').is_file()
        return
    timing = defaultdict(list)
    for line in (folder/'trial.log').read_text().splitlines():
        label, _, ns = line.rpartition(',')
        if not label or not ns.isdigit():
            continue
        label = label.split(' · ')[0].split(' light ')[0].split(' frame ')[0].split(' group ')[0]
        timing[label].append(int(ns)/1e6)
    assert len(timing['Total']) == 1 and len(timing['Reading']) == count
    phases = ['Measuring flats','Combining pixels']
    if mode == 'weighted':
        phases += ['Building masters','Measuring sky noise']
    for label in phases:
        assert len(timing[label]) > 1 and len(timing['Cancel '+label]) == 1
    failed = []
    for label, values in timing.items():
        p95 = sorted(values)[math.ceil(len(values)*.95)-1]
        print(mode, size, label, len(values), 'p95', round(p95,2), 'max', round(max(values),2), 'ms')
        if label != 'Total' and (max(values)>500 or (not label.startswith('Cancel ') and p95>100)):
            failed.append(label)
    digest = sha256(folder/'result.fit')
    assert digest == expected, digest
    print('Exact export and reopen', digest, flush=True)
    assert not failed, failed


def main():
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cli', type=Path)
    parser.add_argument('raw', type=Path)
    parser.add_argument('verified', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--split', choices=['development','validation','combined'], default='development')
    parser.add_argument('--weighted', action='store_true')
    args = parser.parse_args()
    raw = args.raw.resolve()
    rows = list(inventory(raw, args.split))
    check_roster(rows, args.split)
    paths, roles = selection(rows)
    excluded = [(p,c) for p,c,ok,_,_ in rows if not ok]
    paths.extend(p for p,_ in excluded)
    included = len(roles)
    roles += ''.join(c for _,c in excluded)
    dest = args.output.resolve()
    dest.mkdir()
    with tempfile.TemporaryDirectory() as work:
        app = Path(work)/'app'
        build(app)
        for compact in (True,False):
            tag = 'compact' if compact else 'default'
            modes = ['quality','frames','mean']
            if args.weighted:
                modes.append('weighted')
            for mode in modes:
                folder = dest/(tag+'-'+mode)
                expected = None
                if mode == 'mean':
                    expected = sha256(args.verified/'master.fit')
                if mode == 'weighted':
                    # The pinned reference is the first light for sky normalization.
                    ordered = [paths[7], *paths[:7], *paths[8:included]]
                    expected_file = dest/(tag+'-pinned.fit')
                    subprocess.run([args.cli.resolve(),'calibrate',roles[:included],'weighted',expected_file,
                                    CHOICE,*ordered], check=True, timeout=300)
                    expected = sha256(expected_file)
                host(app/'trial',paths,roles,included,folder,compact,mode,expected)
    assert rows == list(inventory(raw, args.split))


if __name__ == '__main__':
    main()
