"""Independently predict calendar and night selections from public headers."""
import argparse
from collections import Counter
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile

from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]


def verify(data, rows):
    paths = []
    for row in rows:
        path = data/f"{row['id']}.fits.fz"
        with path.open('rb') as f:
            assert hashlib.file_digest(f, 'sha256').hexdigest() == row['sha256']
        paths.append(path)
    return paths


def date(row, night):
    stamp = dt.datetime.fromisoformat(row['time'])
    return (stamp - dt.timedelta(hours=12 if night else 0)).date()


def predict(target, row, night):
    if row['split'] == 'control' or date(row, night) != date(target, night):
        return '-'
    if row['role'] in 'LF' and target['band'] != row['band']:
        return '-'
    return row['role']


def trial(tool, paths, rows):
    output = subprocess.run([tool, *paths], capture_output=True, text=True, timeout=60)
    assert output.returncode == 0, (output.returncode, output.stderr[:240])
    records = output.stdout.splitlines()
    label, ns, roles = records.pop(0).split(',')
    assert label == 'Import' and roles == ''.join(row['role'] for row in rows)
    print('Header import',len(roles),'in',int(ns)/1e6,'ms')
    seen = set()
    totals = Counter()
    ticks = []
    midpoints = set()
    for line in records:
        if line.startswith('Midpoint,'):
            _, index, seconds, midpoint_ticks = line.split(',')
            i = int(index)
            assert i not in midpoints and rows[i]['role'] == 'L'
            with fits.open(paths[i]) as hdus:
                header = hdus['SCI'].header
                assert header['DATE-OBS'] == rows[i]['time']
                assert header['EXPTIME'] == 300
            # This May 2026 sequence is after all 27 UTC leap insertions.
            epoch = dt.datetime(1858, 11, 17)
            delta = dt.datetime.fromisoformat(rows[i]['time']) - epoch
            assert int(seconds) == delta.days*86400 + delta.seconds + 27 + 150
            assert int(midpoint_ticks) == delta.microseconds*2000
            midpoints.add(i)
            continue
        i, grouping, ns, selected, status = line.split(',', 4)
        ticks.append(int(ns)/1e6)
        night = grouping == '2'
        key = (int(i), grouping)
        assert grouping in ('1', '2') and key not in seen
        seen.add(key)
        target = rows[int(i)]
        assert target['role'] == 'L'
        expected = ''.join(predict(target, row, night) for row in rows)
        assert selected == expected, (key, [(r['id'], a, b) for r, a, b in zip(rows, selected, expected) if a != b])
        counts = tuple(selected.count(c) for c in 'LBDF')
        names = ('light','bias','dark','flat')
        labels = [word + ('s' if n != 1 and word != 'bias' else '') for word,n in zip(names,counts)]
        present = ' · '.join(f'{n} {name}' for n,name in zip(counts,labels) if n)
        missing = [name for n,name in zip(counts,labels) if not n]
        message = ('No matching ' + ', '.join(missing) + ' · ' if missing else '') + present
        assert status == message, (key, status, message)
        totals[target['band'], str(date(target,night)), 'Night' if night else 'Date', counts, status] += 1
    assert len(midpoints) == roles.count('L')
    print('UTC midpoints', len(midpoints), 'exact')
    assert len(seen) == 2*roles.count('L')
    for key, n in sorted(totals.items()):
        print(n, *key)
    p95 = sorted(ticks)[math.ceil(.95*len(ticks))-1]
    print('Decisions', len(seen)*len(rows), 'match p95 ms', p95, 'max', max(ticks))
    assert p95 <= 100


def main():
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('data', type=Path)
    p.add_argument('--manifest', type=Path, default=ROOT/'tracking/tenerife.json')
    args = p.parse_args()
    rows = json.loads(args.manifest.read_text())
    paths = verify(args.data, rows)
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        for name in ('package.blood', 'package.lock'):
            shutil.copyfile(ROOT/name, root/name)
        shutil.copytree(ROOT/'src', root/'src')
        main = root/'src/main.blood'
        main.write_text(main.read_text().split('pub fn main()')[0])
        shutil.copyfile(ROOT/'tests/roster.blood.in', root/'src/test_roster.blood')
        subprocess.run(['blood','pkg','fetch'], cwd=root, check=True)
        subprocess.run(['blood','build','-o','sample'], cwd=root, check=True)
        trial(root/'sample', paths, rows)
    assert verify(args.data, rows) == paths


if __name__ == '__main__':
    main()
