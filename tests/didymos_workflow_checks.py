"""Exercise the paired trial driver on a disposable cross-midnight scene."""
import argparse
import copy
import json
from pathlib import Path
import tempfile

import numpy as np
from astropy.io import fits

import didymos_trial_checks
import didymos_workflow as workflow
from dslr import sha


def refuses(fn):
    try:
        fn()
    except (AssertionError, ValueError, FileNotFoundError):
        return
    raise AssertionError('Changed evidence unexpectedly accepted')


def scene(folder):
    frames, files = didymos_trial_checks.planted(folder)
    rng = np.random.default_rng(42)
    for path in files:
        z, h = fits.getdata(path, header=True)
        image = rng.normal(150., 3., (1024, 1024)).astype('f4')
        image[:z.shape[0],:z.shape[1]] = z
        path.unlink()
        fits.writeto(path, image, h, checksum=True)
        path.chmod(0o400)
    return files, dict(band='planted', frames=frames, failures=[])


def check(cli, siril, root):
    files, positions = scene(root)
    original = list(map(sha, files))
    receipt = root/'positions.json'
    receipt.write_text(json.dumps(positions))
    def run(action, src=files, pos=positions, name='test'):
        return workflow.execute(action, cli, siril, src, pos,
                                {'positions':receipt}, root/name)
    run('reports')
    refuses(lambda:run('paired',files[::-1]))
    saved = receipt.read_bytes()
    receipt.write_bytes(saved+b' ')
    refuses(lambda:run('paired'))
    receipt.write_bytes(saved)
    missing = copy.deepcopy(positions)
    missing['failures'] = [[146,'target missing']]
    missing['frames'][0]['target'] = 'missing'
    receipt.write_text(json.dumps(missing))
    run('reports', pos=missing, name='missing')
    receipt.write_bytes(saved)
    for split in ('full','gap'):
        p = root/'missing'/split/'reports/motion.json'
        assert json.loads(p.read_bytes())['blocked'] == 'unverified endpoint'
    run('paired')
    runs = list((root/'test').glob('*/*/*/*/result.json'))
    assert len(runs) == 2*2*6*2
    times = [r.stat().st_mtime_ns for r in runs]
    run('paired')
    assert [r.stat().st_mtime_ns for r in runs] == times
    item = root/'test/gap/tracked/1/blood/result.json'
    before = item.read_bytes()
    item.write_bytes((root/'test/gap/tracked/2/blood/result.json').read_bytes())
    refuses(lambda:run('paired'))
    row = json.loads(before)
    row['rss'] = 1
    item.write_text(json.dumps(row))
    refuses(lambda:run('quality'))
    item.write_bytes(before)
    run('quality')
    for split in ('full','gap'):
        folder = root/'test'/split
        q = json.loads((folder/'quality.json').read_bytes())
        assert not q['identity_failures']
        for name in ('unaligned','tracked'):
            pair = json.loads((folder/name/'paired.json').read_bytes())
            assert all(p['completed']==5 and p['distinct_pixels']==1 for p in pair.values())
            assert all(p['warm']['launches']==(1 if k=='siril' and name=='unaligned' else 2)
                       for k,p in pair.items())
            blood = q['cases'][name]['blood']
            assert all(blood['checks'].values()), blood['checks']
            assert blood['score']['sampling']['expected_negative'] > 0
            assert blood['score']['sampling']['complete'] > 0
        plain = q['cases']['unaligned']['siril']['score']
        assert plain['unit'] == 'as_written' and 'scale_to_adu' not in plain
        assert q['cases']['tracked']['siril']['score']['track']['passed']
        assert not q['cases']['tracked']['siril']['checks']['negative']
    assert list(map(sha, files)) == original
    print('Planted full and gap paired, signed and reopened. Changed evidence refused.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli', type=Path)
    arg.add_argument('siril', type=Path)
    a = arg.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        check(a.cli.resolve(), a.siril.resolve(), Path(tmp))
