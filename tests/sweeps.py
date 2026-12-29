"""Run the original joint geometry and comparison on the frozen SWEEPS visits."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import warnings

from astropy.wcs import FITSFixedWarning

from flip_siril import write
import joint_trial
import omega
import standards
import tucanae

PLAN = tucanae.BASE/'sweeps-plan.json'
DIGEST = '27dd5d704df0cddfb99ad60e000d756f28268e9d938a83233d96fb1fe283a0bf'
CLI = 'ae3b848e464a99b830a8e2b335f2ad5fc814b96d3f0d8d803c48ec9aed8a771c'
SIRIL = '7187d3d2be83fac24528c06591c305b96a6aa0e53b1834f9ba3e27a1bc2666c4'


def validate(rows):
    assert [r['band'] for r in rows] == ['F160W']*6+['F110W']
    assert [r['id'][4:6] for r in rows] == ['08']+['03']*4+['04','06']
    assert len({r['id'] for r in rows}) == 7
    prior = {r['id'] for name in ('development','validation','rotated') for r in joint_trial.products(name)}
    for r in rows:
        k = r['id']
        assert len(k) == 9 and k.isascii() and k.isalnum() and k.startswith('id7n') and k.endswith('q')
        assert k not in prior and r['proposal'] == 14711 and r['seconds'] >= 650
    assert all(u['mjd'] < v['mjd'] for u, v in zip(rows[:5], rows[1:6], strict=True))
    for other in rows[1:6]:
        assert 178 < (rows[0]['edge_deg']-other['edge_deg']) % 360 < 182


def plan():
    assert omega.sha(PLAN) == DIGEST
    rows = json.loads(PLAN.read_bytes())
    validate(rows)
    return rows


def acquire(cache, rows, download):
    files = {}
    if download:
        cache.mkdir(exist_ok=True)
    for row in rows:
        key = row['id']
        p = cache/(key+'_flt.fits')

        def check(data):
            assert data.startswith(b'SIMPLE  =') and len(data) % 2880 == 0
            tucanae.verify(BytesIO(data), row)

        def get():
            return standards.fetch(omega.ROOT+p.name, 32*1024**2, 600)

        standards.verified_file(p, download, 32*1024**2, get, check)
        files[key] = dict(sha256=omega.sha(p), size=p.stat().st_size, embedded=tucanae.verify(p,row))
        print(key, files[key], flush=True)
    return files


def verify_lock():
    manifest = json.loads((PLAN.parent/'sweeps-lock.json').read_bytes())
    assert manifest['cli'] == CLI and manifest['siril'] == SIRIL and manifest['manifest'] == DIGEST
    assert len(manifest['scripts']) == 19
    for name, digest in manifest['scripts'].items():
        assert Path(name).name == name and omega.sha(Path(__file__).with_name(name)) == digest


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('stage', choices=['sources','geometry','paired'])
    for k in ('cli','siril','cache','receipt','out'):
        arg.add_argument(k, type=lambda s: Path(s).resolve())
    a = arg.parse_args()
    verify_lock()
    rows = plan()
    assert omega.sha(a.cli) == CLI and omega.sha(a.siril) == SIRIL
    download = a.stage == 'sources'
    if download:
        assert not a.receipt.exists()
    else:
        assert a.receipt.is_file()
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', FITSFixedWarning)
        before = acquire(a.cache, rows, download)
        verify_lock()
        if download:
            write(a.receipt, before)
            return
        assert before == json.loads(a.receipt.read_bytes())
        a.out.mkdir()
        try:
            detectors = joint_trial.extract(a.cache, rows, a.out/'sources')
            if a.stage == 'geometry':
                tests = joint_trial.geometry(a.cli, detectors)
            else:
                tests = joint_trial.experiment(a.cli, a.siril, detectors, a.out, 5)
            write(a.out/'checks.json', tests)
            print('Failed checks', [key for key, value in tests.items() if not value], flush=True)
            assert all(tests.values())
        finally:
            verify_lock()
            assert all(omega.sha(a.cache/(k+'_flt.fits')) == v['sha256'] for k,v in before.items())
            assert omega.sha(a.cli) == CLI and omega.sha(a.siril) == SIRIL
            print('Seven originals and both executables unchanged', flush=True)


if __name__ == '__main__':
    main()
