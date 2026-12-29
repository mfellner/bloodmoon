"""Prepare the verified UTC-date session without changing the paired recipes."""
import argparse
from pathlib import Path
import shutil
import subprocess

from dslr import sha
from flip_siril import write
import helix


def prepare(cli, siril, lab, out):
    manifest = helix.read(helix.LOCK)
    assert helix.lock(cli, siril) == manifest
    receipt = lab/'receipt.json'
    group, controls = helix.sources(lab/'raw', receipt)
    all_files = helix.paths(group)+controls
    before = list(map(sha, all_files))
    assert helix.read(lab/'setup.json') == dict(lock=sha(helix.LOCK), receipt=sha(receipt), files=before)
    helix.require_audit(lab)
    helix.require_pairs(lab/'pairs')
    rows = []
    for p, r in zip(all_files, helix.inventory(), strict=True):
        assert p.name == r[1]
        rows.append([p.name, sha(p), r[3], r[7]=='field'])
    assert ''.join(role for _, _, role, keep in rows if keep) == helix.ROLES
    out.mkdir()
    master, report = out/'master.fit', out/'master.csv'
    warm = lab/'pairs/warm/blood/average.fit'
    calibrated = lab/'audit/registration.csv'
    shutil.copyfile(warm, master)
    shutil.copyfile(calibrated, report)
    assert sha(master) == sha(warm) and sha(calibrated) == sha(report)
    raw = out/'raw.csv'
    with raw.open('xb') as f:
        subprocess.run([cli, 'registration', 'similarity', *group['L']], stdout=f, check=True, timeout=90)
    assert raw.read_bytes() != report.read_bytes()
    assert before == list(map(sha, all_files))
    assert helix.lock(cli, siril) == manifest
    result = dict(rows=rows, sha256=sha(master), raw=sha(raw), calibrated=sha(report),
                  registered=True, shape=[2400,2400], grouping='date', field=True)
    write(out/'check.json', result)
    print('UTC date', len(helix.ROLES), 'of', len(rows), result['sha256'])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for key in ('cli','siril','lab','out'):
        arg.add_argument(key, type=lambda s: Path(s).resolve())
    a = arg.parse_args()
    prepare(a.cli, a.siril, a.lab, a.out)
