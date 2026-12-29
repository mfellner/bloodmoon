"""Verify the frozen M31 five-pair timing receipt and optional CPU candidate.

Use the same privately retained lab as dslr_night.py. Export only hashes,
workload counts and numerical results. Check all interrupted cases separately.
"""
import argparse
from itertools import product
import json
from pathlib import Path
import tempfile

import numpy as np

from dslr import sha
import dslr_night as night
from flip_siril import write


HERE = Path(__file__).resolve().parent
BASELINE = 'a1fd55a2b9c3a03783c64e47b5b70b2a625d7214ec651bd968f958747977837d'
FROZEN = 'f4dc86bf6373483a1c87da4a79f59b6d842928dfd5113354a0b8616808d1e204'
SIRIL = '7187d3d2be83fac24528c06591c305b96a6aa0e53b1834f9ba3e27a1bc2666c4'


def read(path):
    return json.loads(path.read_bytes())


def check_arm(folder, engine):
    row = read(folder/'result.json')
    names = ('decode','stack','reopen') if engine == 'blood' else ('calibrate','register')
    logs = [read(folder/(name+'.json')) for name in names]
    assert len(logs) == row['process_launches'] and logs == row['steps']
    assert all(r['exit'] == 0 and r['seconds'] > 0 and r['peak_rss'] > 0 for r in logs)
    assert row['rss'] == max(r['peak_rss'] for r in logs)
    assert row['handoff_seconds'] >= 0
    assert row['startup_to_reopen'] == sum(r['seconds'] for r in logs)+row['handoff_seconds']
    for key in ('logical','allocated','files'):
        a, b = row['first'][key], row['second'][key]
        assert min(a,b) > 0 and row['largest_stage'][key] == (a+b if engine == 'blood' else max(a,b))
    summary = dict(seconds=row['startup_to_reopen'], rss=row['rss'], stages_s=[r['seconds'] for r in logs],
                   transfers_s=row['handoff_seconds'], launches=len(logs), sha256=row['sha256'],
                   **row['largest_stage'])
    if engine == 'siril':
        seq = folder/'light_.seq'
        lines = seq.read_text().splitlines()
        assert [int(r.split()[2]) for r in lines if r.startswith('I ')] == [1]*44
        assert len([r for r in lines if r.startswith('R1 ')]) == 44
        summary['sequence'] = sha(seq)
    return row, summary


def ratios(b, s):
    """Enumerate all equally probable 5-pair bootstrap draws of median ratios."""
    assert len(b) == len(s) == 5
    draws = np.array(list(product(range(5), repeat=5)))
    result = {}
    for key in ('seconds','rss','logical','allocated'):
        a = np.array([x[key] for x in b], dtype=float)
        d = np.array([x[key] for x in s], dtype=float)
        ratio = a/d
        result[key] = dict(median=float(np.median(ratio)), below=int((ratio < 1).sum()),
                           interval95=np.percentile(np.median(ratio[draws],axis=1),[2.5,97.5]).tolist())
    return result


def matched(lab, recipe):
    roots = lab/'pairs'
    inventory = HERE.parent/'tracking/m31-inputs.json'
    rows = read(inventory)
    assert read(lab/'inputs.json') == rows
    inputs = [r['sha256'] for r in rows if r['role'] != 'excluded']
    assert len(inputs) == 82
    lock = read(roots/'inputs.json')
    assert lock['siril'] == SIRIL and lock['recipe'] == recipe and lock['inputs'] == inputs
    assert read(lab/'setup.json') == dict(cli=lock['cli'], siril=SIRIL, incompatible=[])
    runs = read(roots/'paired.json')
    report = dict(inventory=sha(inventory), recipe=recipe, cli=lock['cli'], siril_cli=SIRIL,
                  paired=sha(roots/'paired.json'), label_order=['warm','1','2','3','4','5'])
    for engine in ('blood', 'siril'):
        stats = runs[engine]
        ref = night.identity(roots/'warm'/engine/'average.fit')
        assert stats['distinct_pixels'] == 1
        verified = []
        for label, recorded in zip(report['label_order'], [stats['warm'], *stats['trials']], strict=True):
            raw, row = check_arm(roots/label/engine, engine)
            assert raw == recorded
            for key, value in ref.items():
                if key != 'sha256' or label == 'warm' or engine == 'blood':
                    assert raw[key] == value, (label,engine,key)
            verified.append(row)
        for key in ('seconds','rss','logical','allocated'):
            observed = sorted(r[key] for r in verified[1:])
            assert observed[::2] == stats['startup_to_reopen' if key == 'seconds' else key]
        report[engine] = dict(**ref, warm=verified[0], trials=verified[1:])
    report['blood_over_siril'] = ratios(report['blood']['trials'], report['siril']['trials'])
    return report


def verify(lab, candidate=None):
    recipe = sha(HERE/'dslr_night.py') if candidate else BASELINE
    report = matched(lab,recipe)
    if not candidate:
        assert report['cli'] == FROZEN
    if candidate:
        prior = read(candidate)
        assert prior['cli'] == FROZEN and prior['recipe'] == BASELINE
        assert report['inventory'] == prior['inventory'] and report['siril_cli'] == prior['siril_cli']
        assert report['blood']['sha256'] == prior['blood']['sha256']
        assert report['siril']['pixels'] == prior['siril']['pixels']
        report['baseline'] = sha(candidate)
    return report


def controls(root):
    row = dict(seconds=1., rss=1, logical=100, allocated=200)
    assert ratios([row]*5, [dict(row, seconds=2.)]*5)['seconds'] == dict(
        median=.5, below=5, interval95=[.5,.5])
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name in ('calibrate','register'):
            (folder/(name+'.json')).write_bytes((root/(name+'.json')).read_bytes())
        (folder/'result.json').write_bytes((root/'result.json').read_bytes())
        seq = folder/'light_.seq'
        seq.write_bytes((root/seq.name).read_bytes())
        assert check_arm(folder,'siril') == check_arm(root,'siril')
        before = seq.read_bytes()
        seq.write_bytes(before.replace(b'I 1 1',b'I 1 0',1))
        try:
            check_arm(folder,'siril')
        except AssertionError:
            print('Excluded first exposure detected')
        else:
            raise AssertionError('Changed selection accepted')
        seq.write_bytes(before)
        result = read(folder/'result.json')
        result['startup_to_reopen'] -= 0.01
        (folder/'result.json').write_text(json.dumps(result))
        try:
            check_arm(folder,'siril')
        except AssertionError:
            print('Inconsistent trial time detected')
        else:
            raise AssertionError('Changed timing accepted')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('lab', type=Path)
    arg.add_argument('report', nargs='?', type=Path)
    arg.add_argument('--baseline', type=Path)
    a = arg.parse_args()
    controls(a.lab/'pairs/warm/siril')
    if a.report:
        result = verify(a.lab, a.baseline)
        write(a.report, result)
        print(result['blood_over_siril'])
