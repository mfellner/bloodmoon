"""BM-062. Matched reductions of the single-read NGC 896 night.

Run audit, paired, quality and recovery separately. Never issue a timing
claim for a failed arm. See tracking/ngc896.md for the frozen selection.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import numpy as np
from astropy.io import fits

import dslr_night as common
from dslr import sha
from dslr_registration import read_report
from flip_siril import write
from lco import measure
import ngc896
import paired_recovery
import sutherland

NAMES = dict(L='light', B='bias', D='dark', F='flat')
SIZE = (2400, 2400)


def script_hashes():
    names = ('mono_night', 'ngc896', 'dslr_night', 'sutherland', 'mono_quality',
             'lco', 'paired_recovery', 'dslr_positions', 'dslr_registration',
             'dslr_quality', 'flip', 'flip_siril', 'flip_quality', 'apophis_means')
    return {name: sha(Path(__file__).with_name(name+'.py')) for name in names}


def verify_sources(raw, split, fetch_receipt):
    if split == 'development':
        assert sha(fetch_receipt) == '993c3cd68760c6c0c54c3d61c24aa94236208640577c5f743ffff4b32cd9aaf3'
    receipt = ngc896.check(raw, split)
    assert receipt == json.loads(fetch_receipt.read_text())
    rows, bad = ngc896.inventory(split)
    sources = {c: [raw/r[1] for r in rows if r[3] == c] for c in NAMES}
    return sources, [raw/r[1] for r in bad]


def identity(master):
    a, h = fits.getdata(master, header=True)
    assert h['BITPIX'] == -32 and a.shape == SIZE and np.isfinite(a).all()
    return dict(pixels=hashlib.sha256(a.tobytes()).hexdigest(), sha256=sha(master),
                negative=int((a < 0).sum()), zeros=int((a == 0).sum()),
                value_range=[float(a.min()), float(a.max())], order=h.get('ROWORDER'))


def roles(group):
    assert list(group) == list(NAMES)
    return ''.join(k*len(g) for k, g in group.items())


def copies(folder, sources):
    group = {}
    for c, files in sources.items():
        dest = folder/NAMES[c]
        dest.mkdir()
        group[c] = []
        for i, p in enumerate(files, 1):
            test = dest/f'frame{i:05}.fits.fz'
            shutil.copyfile(p, test)
            test.chmod(0o400)
            assert sha(test) == sha(p)
            group[c].append(test)
    return group


def prepare(group, aligned):
    script = ['requires 1.4.0', 'setcpu 1', 'set32bits']
    for key in group:
        name = NAMES[key]
        script += ['cd '+name, f'convert {name} -out=../work', 'cd ..']
    script += ['cd work', 'stack bias median -nonorm -out=bias_m',
               'stack dark median -nonorm -out=dark_m',
               'calibrate flat -bias=bias_m.fit',
               'stack pp_flat median -nonorm -out=flat_m',
               'calibrate light -dark=dark_m.fit -flat=flat_m.fit']
    name = 'pp_light'
    if aligned:
        script += ['load pp_light_00001.fit', 'setref pp_light 1',
                   'register pp_light -transf=similarity -interp=linear']
        name = 'r_pp_light'
    return script+[f'stack {name} mean none -nonorm -out=average', 'load average.fit']


def check_conversion(work, group):
    total = 0
    for role, files in group.items():
        outputs = sorted(work.glob(NAMES[role]+'_*.fit'))
        outputs = [p for p in outputs if re.fullmatch(r'[a-z]+_\d{5}\.fit', p.name)]
        assert len(outputs) == len(files), (role, len(outputs))
        for i, (src, dst) in enumerate(zip(files, outputs, strict=True), 1):
            assert dst.name == f'{NAMES[role]}_{i:05}.fit'
            reference = fits.getdata(src)
            converted = fits.getdata(dst)
            np.testing.assert_array_equal(reference, converted)
            total += reference.size
    print('Siril exact integer samples', total, flush=True)
    return total


def check_stack(out, work, aligned, n):
    log = (out/'run.log').read_text(errors='replace')
    assert re.search(rf'\b{n} images have been stacked', log)
    assert 'Not using rejection for stacking' in log
    for key, value in [('Pixel combination', 'average'), ('Input normalization', 'none'),
                       ('Output normalization', 'disabled'), ('Pixel rejection', 'none')]:
        assert re.search(key+r' [ .]+ '+value+r'\b', log)
    src = work/'pp_light_.seq'
    lines = src.read_text().splitlines()
    shutil.copyfile(src, out/src.name)
    flags = [int(s.split()[2]) for s in lines if s.startswith('I ')]
    assert flags == [1]*n
    assert len(list(work.glob('pp_light_*.fit'))) == n
    if aligned:
        assert len(list(work.glob('r_pp_light_*.fit'))) == n
        frames = [s for s in lines if s.startswith('R0 ')]
        assert len(frames) == n
        np.testing.assert_array_equal(np.fromstring(frames[0].split(' H ')[1], sep=' '),
                                      np.eye(3).ravel())


def reduce(cli, siril, sources, result, engine, warm=False, aligned=True):
    result.mkdir()
    with tempfile.TemporaryDirectory(dir=result) as tmp:
        stage = Path(tmp)
        group = copies(stage, sources)
        before = list(map(sha, common.paths(group)))
        work = stage/'work'
        work.mkdir()
        master = work/'average.fit'
        if engine == 'blood':
            recipe = sutherland.command(common.paths(group), roles(group), master,
                                        *(['--similarity'] if aligned else []))
            steps = [paired_recovery.timed(result/'run.log', stage, [cli, *recipe]),
                     paired_recovery.timed(result/'reopen.log', stage, [cli, 'info', master])]
        else:
            assert engine == 'siril'
            cmd = common.siril_cmd(siril, stage, prepare(group, aligned))
            steps = [paired_recovery.timed(result/'run.log', stage, cmd)]
            check_stack(result, work, aligned, len(group['L']))
        summary = dict(steps=steps, rss=max(s['peak_rss'] for s in steps),
                       startup_to_reopen=sum(s['seconds'] for s in steps),
                       process_launches=len(steps), storage=common.footprint(work), **identity(master))
        assert list(map(sha, common.paths(group))) == before
        if engine == 'siril':
            summary['sequence'] = sha(result/'pp_light_.seq')
        if warm:
            if engine == 'siril':
                summary['exact_inputs'] = check_conversion(work, group)
                names = ['bias_m', 'dark_m', 'flat_m']
                for i in range(1, len(group['L'])+1):
                    names.append(f'pp_light_{i:05}')
                    if aligned:
                        names.append(f'r_pp_light_{i:05}')
                summary['intermediate'] = {}
                for name in names:
                    target = result/(name+'.fit')
                    (work/target.name).rename(target)
                    summary['intermediate'][target.name] = sha(target)
            master.rename(result/'average.fit')
        write(result/'result.json', summary)
    return summary


def paired(cli, siril, sources, root):
    root.mkdir(exist_ok=True)
    lock = dict(blood=sha(cli), siril=sha(siril),
                scripts=script_hashes(),
                inputs=list(map(sha, common.paths(sources))))
    receipt = root/'inputs.json'
    if not receipt.exists():
        write(receipt, lock)
    assert json.loads(receipt.read_text()) == lock
    records = {'blood': [], 'siril': []}
    for i in range(6):
        label = 'warm' if not i else str(i)
        folder = root/label
        folder.mkdir(exist_ok=True)
        for engine in (('blood', 'siril') if i % 2 else ('siril', 'blood')):
            assert [sha(cli), sha(siril)] == [lock['blood'], lock['siril']]
            assert lock['inputs'] == list(map(sha, common.paths(sources)))
            assert script_hashes() == lock['scripts']
            print(label, engine, flush=True)
            out = folder/engine
            if (out/'result.json').is_file():
                record = json.loads((out/'result.json').read_text())
                if not i:
                    verify_master(out)
            else:
                assert not out.exists(), 'Preserve the interrupted attempt'
                record = reduce(cli, siril, sources, out, engine, warm=not i)
            records[engine].append(record)
            assert lock['inputs'] == list(map(sha, common.paths(sources)))
    report = {}
    for name, results in records.items():
        report[name] = dict(warm=results[0], trials=results[1:],
                            distinct_pixels=len({s['pixels'] for s in results}))
        for label in ('rss', 'startup_to_reopen', 'logical', 'allocated'):
            values = [r['storage'][label] if label in ('logical', 'allocated') else r[label]
                      for r in results[1:]]
            report[name][label] = [min(values), sorted(values)[2], max(values)]
            print(name, label, report[name][label])
    write(root/'paired.json', report)
    assert all(v['distinct_pixels'] == 1 for v in report.values())


def refusals(cli, files, roles_in, root):
    # The real light and raw dark both have one read. Keep these originals
    # unchanged. Only the missing-bias control uses a five-read dark.
    dark = files[roles_in.index('D')]
    alternate = root/'different-reads.fits.fz'
    assert not alternate.exists()
    shutil.copyfile(dark, alternate)
    with fits.open(alternate, mode='update', disable_image_compression=True) as hdus:
        h = hdus[1].header
        assert h['NSUBREAD'] == 1 and not h['SUBREAD']
        h['NSUBREAD'] = 5
        h['SUBREAD'] = True
    sutherland.failures(cli, files, roles_in, root, missing_bias_dark=alternate)


def audit(cli, siril, sources, controls, root):
    root.mkdir()
    files = common.paths(sources)
    sums = []
    for p in files + controls:
        # The stored compressed HDUs, before any CFITSIO decompression.
        with fits.open(p, disable_image_compression=True) as hdus:
            sums.append([[h.verify_checksum(), h.verify_datasum()] for h in hdus])
    write(root/'integrity.json', sums)
    failed = sum(1 for r in sums if any(v != [1, 1] for v in r))
    print('Incomplete embedded integrity', failed, 'of', len(sums), flush=True)
    sutherland.decode(cli, files, root)
    roles_in = roles(sources)
    cmd = [cli, 'registration', 'similarity', '--roles='+roles_in, ngc896.NIGHT, *files]
    with (root/'registration.csv').open('xb') as f:
        subprocess.run(cmd, stdout=f, check=True, timeout=600)
    transforms = read_report(root/'registration.csv', len(sources['L']))
    print('Registration', transforms.tolist(), flush=True)
    # No matched flat is present for SII. The full-frame dark is the
    # right duration but not the right window. Do not mix the two tests.
    bad = [p for p in controls if fits.getheader(p, 1)['OBSTYPE'] == 'EXPOSE']
    wide = [p for p in controls if p not in bad]
    assert len(bad) == 3 and len(wide) == 1
    short = [sources[c][0] for c in 'BDF']
    for label, inputs in (('sii', bad+short),
                          ('window', sources['L']+[short[0], wide[0], short[2]])):
        measure(cli, root, label, sutherland.command(inputs, 'LLLBDF', 'invalid.fit'), expected=1)
        assert not (root/'invalid.fit').exists()
    for engine in ('blood', 'siril'):
        reduce(cli, siril, sources, root/engine, engine, warm=True, aligned=False)
    shutil.copyfile(root/'blood/average.fit', root/'master.fit')
    sutherland.reference(files, roles_in, root/'master.fit')
    refusals(cli, files, roles_in, root)
    assert not failed, 'Retain the archive failures in the report'


def verify_master(folder):
    record = json.loads((folder/'result.json').read_text())
    actual = identity(folder/'average.fit')
    assert all(record[k] == value for k, value in actual.items())
    if folder.name == 'siril':
        assert record['sequence'] == sha(folder/'pp_light_.seq')
        assert record['exact_inputs'] == 52*2400*2400 and record['intermediate']
        for filename, digest in record['intermediate'].items():
            assert Path(filename).name == filename and sha(folder/filename) == digest
    return record


def recovery(cli, siril, group, warm, root):
    root.mkdir()
    master = warm/'blood/average.fit'
    assert sha(master) == json.loads((warm/'blood/result.json').read_text())['sha256']
    paired_recovery.blood(cli, common.paths(group), roles(group), master, root/'blood', [ngc896.NIGHT])
    master = warm/'siril/average.fit'
    assert sha(master) == json.loads((warm/'siril/result.json').read_text())['sha256']
    reference = identity(master)
    paired_recovery.siril_bad(siril, root/'bad', master)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp)
        copied = copies(stage, group)
        work = stage/'work'
        work.mkdir()
        images = common.paths(copied)
        before = list(map(sha, images))
        command = common.siril_cmd(siril, stage, prepare(copied, True))

        def ready():
            return any(p.stat().st_size >= 4*SIZE[0]*SIZE[1] for p in work.glob('r_pp_light_*.fit'))

        duration = paired_recovery.interrupt(command, stage, root, ready, work/'average.fit')
        assert list(map(sha, images)) == before
        record = dict(seconds=duration, partial=common.footprint(work),
                      registered=len(list(work.glob('r_pp_light_*.fit'))))
        write(root/'interrupted.json', record)
    result = reduce(cli, siril, group, root/'fresh', 'siril')
    assert result['pixels'] == reference['pixels'] and result['order'] == reference['order']
    assert sha(master) == reference['sha256']
    record.update(retry=result['startup_to_reopen'], pixels=result['pixels'])
    write(root/'recovery.json', record)
    print('Siril fresh retry verified', result['pixels'])


def audit_state(lab):
    files = ('setup.json', 'audit/registration.csv', 'audit/integrity.json',
             'audit/blood/result.json', 'audit/siril/result.json')
    return {name: sha(lab/name) for name in files}


def require_audit(lab):
    receipt = json.loads((lab/'audit/complete.json').read_text())
    assert receipt == audit_state(lab), 'Incomplete or changed detector audit'
    for engine in ('blood', 'siril'):
        verify_master(lab/'audit'/engine)


def require_pairs(lab):
    pairs = json.loads((lab/'pairs/paired.json').read_text())
    for engine in ('blood', 'siril'):
        row = pairs[engine]
        assert len(row['trials']) == 5 and row['distinct_pixels'] == 1
        stats = [row['warm'], *row['trials']]
        for label, recorded in zip(('warm', '1', '2', '3', '4', '5'), stats, strict=True):
            result = lab/'pairs'/label/engine
            assert recorded == json.loads((result/'result.json').read_text())
            assert recorded['pixels'] == stats[0]['pixels']
            if engine == 'siril':
                assert recorded['sequence'] == sha(result/'pp_light_.seq')
        assert verify_master(lab/'pairs/warm'/engine) == row['warm']


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('stage', choices=['audit', 'paired', 'quality', 'recovery'])
    arg.add_argument('--split', choices=['development', 'validation'], default='development')
    for key in ('cli', 'siril', 'raw', 'receipt', 'out'):
        arg.add_argument(key, type=lambda s: Path(s).resolve())
    a = arg.parse_args()
    group, controls = verify_sources(a.raw, a.split, a.receipt)
    all_files = common.paths(group)+controls
    before = list(map(sha, all_files))
    lock = dict(split=a.split, cli=sha(a.cli), siril=sha(a.siril), receipt=sha(a.receipt),
                plan=sha(ngc896.PLAN), sha256=before, scripts=script_hashes())
    a.out.mkdir(exist_ok=True)
    setup = a.out/'setup.json'
    if a.stage == 'audit':
        write(setup, lock)
    assert json.loads(setup.read_text()) == lock
    warm = a.out/'pairs/warm'
    if a.stage != 'audit':
        require_audit(a.out)
    if a.stage in ('quality', 'recovery'):
        require_pairs(a.out)
    try:
        if a.stage == 'audit':
            audit(a.cli, a.siril, group, controls, a.out/'audit')
        elif a.stage == 'paired':
            paired(a.cli, a.siril, group, a.out/'pairs')
        elif a.stage == 'quality':
            import mono_quality
            mono_quality.run(a.cli, a.siril, group, a.out/'audit', warm, a.out/'quality')
        else:
            recovery(a.cli, a.siril, group, warm, a.out/'recovery')
    finally:
        assert before == list(map(sha, all_files))
        print('Original hashes verified', len(before), flush=True)
    if a.stage == 'audit':
        assert lock['scripts'] == script_hashes()
        assert lock['cli'] == sha(a.cli) and lock['siril'] == sha(a.siril)
        write(a.out/'audit/complete.json', audit_state(a.out))


if __name__ == '__main__':
    main()
