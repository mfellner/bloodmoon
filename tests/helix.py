"""One sealed SII comparison for BM-062. See tracking/helix.md."""
import argparse
import ast
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from astropy.io import fits

from apophis import acquire
from dslr import sha
from dslr_night import footprint, paths, siril_cmd
from flip_siril import write
from lco import measure
import mono_night as night
import mono_quality
import paired_recovery as recovery
import sutherland

TRACK = Path(__file__).resolve().parents[1]/'tracking'
PLAN = TRACK/'helix-plan.json'
LOCK = TRACK/'helix-lock.json'
DATE = '--masters=median:median:median:date'
ROLES = 'LLL'+'B'*34+'D'*9+'F'*5
SAMPLES = len(ROLES)*2400**2


def read(p):
    return json.loads(p.read_bytes())


def inventory():
    assert sha(PLAN) == '14ee4d0b9d70ca17767df85a88ed27a42f8952e4d4ec5dda8d1f062c7ffe926a'
    rows = read(PLAN)
    assert len(rows) == len({r[0] for r in rows}) == len({r[1] for r in rows}) == 95
    selected = [r for r in rows if r[7] == 'field']
    controls = [r for r in rows if r[7] == 'control']
    assert ''.join(r[3] for r in selected) == ROLES
    assert [(r[3], r[5], r[6]) for r in controls] == [('L', 'H-Alpha', 2400)]*3+[('D', 'opaque', 9600)]
    assert all(r[6] == 2400 and r[5] == ('SII' if r[3] in 'LF' else 'opaque') for r in selected)
    assert all(r[6] == 9600 or r[5] == 'H-Alpha' for r in rows if r not in selected)
    return selected + controls


def verify(p, row):
    _, name, stamp, role, seconds, band, width, _, _ = row
    assert p.name == name
    h = fits.getheader(p, 1)
    date = datetime.fromisoformat(h['DATE-OBS']).replace(tzinfo=timezone.utc)
    assert date == datetime.fromisoformat(stamp) and date.date().isoformat() == '2026-08-31'
    assert h['OBSTYPE'] == dict(B='BIAS', L='EXPOSE', F='SKYFLAT', D='DARK')[role]
    assert (h['INSTRUME'], h['TELESCOP'], h['GAIN'], h['CCDSUM']) == ('sq40', '0m4-63', .78, '1 1')
    assert h['CCDSTEMP'] == 1 and h['NSUBREAD'] == 1 and not h['SUBREAD'] and h['BITPIX'] == 16
    assert (h['FILTER'], h['EXPTIME']) == (band, seconds)
    assert (h['NAXIS1'], h['NAXIS2']) == (width, 2400 if width == 2400 else 6422)
    if width == 2400:
        assert h['CONFMODE'] == 'central30x30' and h['TRIMSEC'] == h['DATASEC'] == '[1:2400,1:2400]'
    else:
        assert h['CONFMODE'] == 'full_frame'
    if role == 'L':
        assert h['OBJECT'] == 'NGC7293'
    if role in 'LD':
        assert seconds == 300
    return (h['CCDSEC'], h['DETSEC'], h['DATASEC'])


def sources(raw, receipt, download=False):
    group = {c: [] for c in night.NAMES}
    controls, records, settings = [], [], set()
    for row in inventory():
        i, name, _, role, _, _, width, purpose, md5 = row
        record = acquire(raw, dict(id=i, filename=name, md5=md5, RLEVEL=0), download)
        p = raw/name
        geometry = verify(p, row)
        if width == 2400:
            settings.add(geometry)
        (group[role] if purpose == 'field' else controls).append(p)
        records.append(record)
        if download:
            print(len(records), i, record['size'], flush=True)
    assert len(settings) == 1 and night.roles(group) == ROLES
    if download:
        write(receipt, records)
    assert read(receipt) == records
    return group, controls


def scripts():
    # Include every local transitive import without importing test entry points.
    here = Path(__file__).resolve().parent
    queue = [here/'helix.py', here/'helix_controls.py']
    found = {}
    while queue:
        path = queue.pop()
        if path.name in found:
            continue
        found[path.name] = sha(path)
        for node in ast.walk(ast.parse(path.read_bytes())):
            if isinstance(node, ast.Import):
                modules = [n.name for n in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules = [node.module]
            else:
                continue
            for key in modules:
                candidate = here/(key+'.py')
                if candidate.is_file():
                    queue.append(candidate)
    return dict(sorted(found.items()))


def lock(cli, siril):
    return dict(cli=sha(cli), siril=sha(siril), plan=sha(PLAN), scripts=scripts())


def command(images, roles, output, *options):
    return ['calibrate', roles, 'mean', output, DATE, *options, *images]


def refusals(cli, files, roles, root):
    def reject(name, args, reason):
        measure(cli, root, name, args, expected=1)
        assert reason in (root/(name+'.log')).read_text(), name
        assert not (root/'rejected.fit').exists()

    first = {c: files[roles.index(c)] for c in 'BDF'}
    short = [*files[:2], first['B'], first['D'], first['F']]
    # Morning and evening calibrations belong to one local night. Noon UTC
    # would separate them. Do not silently drop either set of exposures.
    reject('split-noon', sutherland.command(files, roles, 'rejected.fit'), 'Input')
    for test, key, value in [('dark-length', 'EXPTIME', 299), ('detector', 'CONFMODE', 'offset'),
                             ('wrong-read', 'NSUBREAD', 5), ('wrong-date', 'DATE-OBS', '2026-08-30T16:30:00'),
                             ('missing-bias', 'NSUBREAD', 5)]:
        copy = root/(test+'.fits.fz')
        shutil.copyfile(first['D'], copy)
        with fits.open(copy, mode='update', disable_image_compression=True) as hdus:
            hdus[1].header[key] = value
            if test == 'missing-bias':
                hdus[1].header['SUBREAD'] = True
        if test == 'missing-bias':
            reject(test, command([*short[:2], copy, short[4]], 'LLDF', 'rejected.fit'), 'Add bias')
        else:
            reject(test, command([*short[:3], copy, short[4]], 'LLBDF', 'rejected.fit'),
                   'detector' if test == 'detector' else 'Input')
    flat, h = fits.getdata(first['F'], header=True)
    flat[0, 0] = 0
    fits.writeto(root/'hole.fits', flat, h)
    reject('bad-flat', command(short[:4]+['hole.fits'], 'LLBDF', 'rejected.fit'), 'non-positive flat')
    before = sha(root/'master.fit')
    measure(cli, root, 'collision', command(files, roles, 'master.fit'), expected=1)
    assert sha(root/'master.fit') == before


def reduce(cli, siril, group, out, engine, warm=False, aligned=True):
    if engine == 'siril':
        return night.reduce(cli, siril, group, out, engine, warm, aligned)
    assert engine == 'blood'
    out.mkdir()
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        stage = Path(tmp)
        local = paths(night.copies(stage, group))
        before = list(map(sha, local))
        work = stage/'work'
        work.mkdir()
        master = work/'average.fit'
        args = command(local, ROLES, master, *(['--similarity'] if aligned else []))
        steps = [recovery.timed(out/'run.log', stage, [cli, *args]),
                 recovery.timed(out/'reopen.log', stage, [cli, 'info', master])]
        result = dict(steps=steps, rss=max(s['peak_rss'] for s in steps),
                      startup_to_reopen=sum(s['seconds'] for s in steps),
                      process_launches=len(steps), storage=footprint(work), **night.identity(master))
        assert list(map(sha, local)) == before
        if warm:
            master.rename(out/'average.fit')
        write(out/'result.json', result)
        return result


def audit(cli, siril, group, controls, root):
    root.mkdir()
    files = paths(group)
    sums = []
    for p in files + controls:
        with fits.open(p, disable_image_compression=True) as hdus:
            sums.append([[h.verify_checksum(), h.verify_datasum()] for h in hdus])
    write(root/'integrity.json', sums)
    failed = sum(1 for r in sums if any(v != [1, 1] for v in r))
    print('Incomplete embedded integrity', failed, 'of', len(sums), flush=True)
    sutherland.decode(cli, files, root)
    cmd = [cli, 'registration', 'similarity', '--roles='+ROLES, DATE, *files]
    with (root/'registration.csv').open('xb') as f:
        subprocess.run(cmd, stdout=f, check=True, timeout=600)
    transforms = night.read_report(root/'registration.csv', len(group['L']))
    print('Registration', transforms.tolist(), flush=True)
    b, d, f = (group[c][0] for c in 'BDF')
    for label, inputs in (('ha', [*controls[:3], b, d, f]),
                          ('window', [*group['L'], b, controls[3], f])):
        measure(cli, root, label, command(inputs, 'LLLBDF', 'invalid.fit'), expected=1)
        assert not (root/'invalid.fit').exists()
    for engine in ('blood', 'siril'):
        reduce(cli, siril, group, root/engine, engine, warm=True, aligned=False)
    shutil.copyfile(root/'blood/average.fit', root/'master.fit')
    sutherland.reference(files, ROLES, root/'master.fit')
    refusals(cli, files, ROLES, root)
    assert not failed, 'Retain the archive failures in the report'


def verified(folder):
    record = read(folder/'result.json')
    assert all(record[k] == v for k, v in night.identity(folder/'average.fit').items())
    if folder.name == 'siril':
        assert record['sequence'] == sha(folder/'pp_light_.seq')
        assert record['exact_inputs'] == SAMPLES
        expected = {'bias_m.fit', 'dark_m.fit', 'flat_m.fit'}
        prefixes = ['pp_light'] if folder.parent.name == 'audit' else ['pp_light', 'r_pp_light']
        expected.update(f'{p}_{i:05}.fit' for p in prefixes for i in range(1, 4))
        assert record['intermediate'] == {name: sha(folder/name) for name in expected}
    return record


def require_audit(lab):
    assert read(lab/'audit/complete.json') == night.audit_state(lab), 'Incomplete or changed audit'
    for engine in ('blood', 'siril'):
        verified(lab/'audit'/engine)


def paired(cli, siril, group, root, check):
    root.mkdir()
    rows = dict(blood=[], siril=[])
    for i in range(6):
        label = 'warm' if not i else str(i)
        folder = root/label
        folder.mkdir()
        for engine in (('blood', 'siril') if i % 2 else ('siril', 'blood')):
            check()
            print(label, engine, flush=True)
            result = reduce(cli, siril, group, folder/engine, engine, warm=not i)
            rows[engine].append(result)
    summary = {}
    for name, results in rows.items():
        stats = dict(warm=results[0], trials=results[1:],
                     distinct_pixels=len({s['pixels'] for s in results}))
        for label in ('rss', 'startup_to_reopen', 'logical', 'allocated'):
            values = [r['storage'][label] if label in ('logical', 'allocated') else r[label]
                      for r in results[1:]]
            stats[label] = [min(values), sorted(values)[2], max(values)]
            print(name, label, stats[label])
        summary[name] = stats
    write(root/'paired.json', summary)
    require_pairs(root)


def require_pairs(root):
    pairs = read(root/'paired.json')
    for engine in ('blood', 'siril'):
        row = pairs[engine]
        assert len(row['trials']) == 5 and row['distinct_pixels'] == 1
        assert verified(root/'warm'/engine) == row['warm']
        for i, record in enumerate(row['trials'], 1):
            folder = root/str(i)/engine
            assert read(folder/'result.json') == record and record['pixels'] == row['warm']['pixels']
            if engine == 'siril':
                assert record['sequence'] == sha(folder/'pp_light_.seq')


def restart(cli, siril, group, warm, root):
    root.mkdir()
    recovery.blood(cli, paths(group), ROLES, warm/'blood/average.fit', root/'blood', [DATE])
    master = warm/'siril/average.fit'
    reference = night.identity(master)
    recovery.siril_bad(siril, root/'bad', master)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp)
        copied = night.copies(stage, group)
        work = stage/'work'
        work.mkdir()
        images = paths(copied)
        before = list(map(sha, images))
        recipe = siril_cmd(siril, stage, night.prepare(copied, True))

        def ready():
            return any(p.stat().st_size >= 4*2400**2 for p in work.glob('r_pp_light_*.fit'))

        duration = recovery.interrupt(recipe, stage, root, ready, work/'average.fit')
        assert list(map(sha, images)) == before
        record = dict(seconds=duration, partial=footprint(work),
                      registered=len(list(work.glob('r_pp_light_*.fit'))))
        write(root/'interrupted.json', record)
    result = reduce(cli, siril, group, root/'fresh', 'siril')
    assert result['pixels'] == reference['pixels'] and result['order'] == reference['order']
    assert sha(master) == reference['sha256']
    record.update(retry=result['startup_to_reopen'], pixels=result['pixels'])
    write(root/'recovery.json', record)
    print('Siril fresh retry verified', result['pixels'])


def quality_guard(report):
    width, _, _ = report['paired_95']['width']
    assert .98 <= width <= 1.02, 'FWHM mismatch'
    assert report['paired_95']['snr'][2] >= 1., 'SNR loss beyond uncertainty'


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('stage', choices=['fetch', 'audit', 'paired', 'quality', 'recovery'])
    for key in ('cli', 'siril', 'lab'):
        arg.add_argument(key, type=lambda s: Path(s).resolve())
    a = arg.parse_args()
    lab = a.lab
    assert lock(a.cli, a.siril) == read(LOCK), 'Unsealed executable, plan or script'
    raw, receipt = lab/'raw', lab/'receipt.json'
    if a.stage == 'fetch':
        raw.mkdir(parents=True, exist_ok=True)
        assert not receipt.exists()
    group, controls = sources(raw, receipt, a.stage == 'fetch')
    all_files = paths(group)+controls
    setup = dict(lock=sha(LOCK), receipt=sha(receipt), files=list(map(sha, all_files)))

    def check():
        assert lock(a.cli, a.siril) == read(LOCK)
        assert read(lab/'setup.json') == setup
        assert setup['lock'] == sha(LOCK) and setup['receipt'] == sha(receipt)
        assert setup['files'] == list(map(sha, all_files))

    if a.stage == 'fetch':
        write(lab/'setup.json', setup)
    check()
    if a.stage == 'fetch':
        return
    if a.stage != 'audit':
        require_audit(lab)
    if a.stage in ('quality', 'recovery'):
        require_pairs(lab/'pairs')
    warm = lab/'pairs/warm'
    try:
        if a.stage == 'audit':
            audit(a.cli, a.siril, group, controls, lab/'audit')
        elif a.stage == 'paired':
            paired(a.cli, a.siril, group, lab/'pairs', check)
        elif a.stage == 'quality':
            mono_quality.run(a.cli, a.siril, group, lab/'audit', warm, lab/'quality')
            quality_guard(read(lab/'quality/quality.json'))
        else:
            restart(a.cli, a.siril, group, warm, lab/'recovery')
    finally:
        check()
        print('Original hashes verified', len(all_files), flush=True)
    if a.stage == 'audit':
        write(lab/'audit/complete.json', night.audit_state(lab))
        require_audit(lab)


if __name__ == '__main__':
    main()
