"""Audit the raw fits on identical inputs. This cannot replace the masked gate.

Siril sees only newly staged read-only copies. Keep batches short to limit
scratch space. Each restarts with the first light as reference.
"""
import argparse
import csv
from pathlib import Path
import shutil
import subprocess
import tempfile

from astropy.io import fits
import numpy as np

from flip_siril import models
from reserved import digest, inventory, NIGHTS


SCRIPT = """requires 1.4.0
set32bits
setcpu 1
load light_00001.fit
setref light 1
register light -transf=similarity -interp=linear
"""


def run(args):
    out = args.out.resolve()
    out.mkdir(exist_ok=False)
    files = inventory(args.name, args.raw, out)['L']
    assert digest(out/'inventory.json') == digest(args.gate/'inventory.json')
    h, w = fits.getdata(files[0]).shape
    grid = np.array([[x, y, 1] for x in (0, (w-1)/2, w-1) for y in (0, (h-1)/2, h-1)])
    with (args.gate/'similarity.csv').open() as f:
        rows = list(csv.DictReader(f))
    with (args.gate/'orientation.csv').open() as f:
        expected = list(csv.DictReader(f))
    assert len(rows) == len(files) == len(expected)+1
    gaps, uncertain, diffs = [], [], []
    with (out/'matches.csv').open('x') as table:
        writer = csv.writer(table)
        writer.writerow(['light', 'blood', 'siril', 'independent', 'median_delta_px', 'max_delta_px'])
        for start in range(1, len(files), 24):
            ids = [0, *range(start, min(start+24, len(files)))]
            with tempfile.TemporaryDirectory(dir=out) as tmp:
                folder = Path(tmp)
                for k, idx in enumerate(ids, 1):
                    path = folder/f'light_{k:05}.fit'
                    shutil.copyfile(files[idx], path)
                    path.chmod(0o400)
                    assert digest(path) == digest(files[idx])
                script, config = folder/'trial.ssf', folder/'trial.cfg'
                script.write_text(SCRIPT)
                config.touch()
                with (out/f'{start}.log').open('xb') as f:
                    subprocess.run([args.siril.resolve(), '-d', folder, '-i', config, '-s', script],
                                   stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT,
                                   cwd=folder, timeout=600, check=True)
                seq = out/f'{start}.seq'
                shutil.copyfile(folder/'light_.seq', seq)
                report = folder/'subset.csv'
                with report.open('x') as f:
                    subset = csv.DictWriter(f, fieldnames=rows[0].keys())
                    subset.writeheader()
                    for i in ids:
                        r = rows[i].copy()
                        if r['status'] == 'unmatched':
                            r.update(a='nan', b='nan', dx_px='nan', dy_px='nan')
                        subset.writerow(r)
                maps = models(report, seq, h)
                for k, i in enumerate(ids[1:], 1):
                    a, b = maps['blood'][k], maps['siril'][k]
                    independent = expected[i-1]
                    assert int(independent['light']) == i+1
                    errors = []
                    when = independent['orientation']
                    bm, siril = np.isfinite(a).all(), np.isfinite(b).all()
                    if bm and siril:
                        delta = np.linalg.norm((a-b)[:2]@grid.T, axis=0)
                        errors = [np.median(delta), delta.max()]
                        diffs.append(errors)
                    else:
                        gaps.append((i+1, bool(bm), bool(siril)))
                    entry = [i+1, rows[i]['status'], ('flipped' if b[0, 0] < 0 else 'upright')
                             if siril else 'missing', when, *errors]
                    writer.writerow(entry)
                    if when == 'uncertain':
                        uncertain.append(entry)
            table.flush()
            print('Checked through light', ids[-1]+1)
    print('Uncertain independent orientation', len(uncertain), uncertain[:10])
    print('Missing', len(gaps), gaps[:15])
    if diffs:
        d = np.array(diffs)
        print('Paired', len(d), 'median of grid medians', np.median(d[:, 0]),
              'p95 and worst grid maxima', np.percentile(d[:, 1], [95, 100]))
    if gaps:
        raise SystemExit('Missing raw transforms')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    parser = argparse.ArgumentParser()
    parser.add_argument('siril', type=Path)
    parser.add_argument('name', choices=NIGHTS)
    parser.add_argument('raw', type=Path)
    parser.add_argument('gate', type=Path)
    parser.add_argument('out', type=Path)
    run(parser.parse_args())
