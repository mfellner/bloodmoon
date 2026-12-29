"""Run the frozen Sinistro moving-target workflow in isolated scratch directories.

The calibration and registration trials begin on byte-identical assembled
detectors. Measure conversion separately. Never submit exposures for analysis.
"""
import argparse
import json
from pathlib import Path
import shutil
import tempfile

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

from apophis_motion import subsets
from dslr import sha
from dslr_registration import master
from dslr_night import footprint, paths
from flip_siril import write
from paired_recovery import timed
from sinistro_cli import compare
from sinistro_reference import edge_rows, inventory, verify
from sinistro_trial import NAMES, reports, reduce


def sources(raw, rows, refs):
    return {'L': [raw/r[1] for r in rows], 'B': [raw/r[1] for r in refs if r[7] == 'BIAS'],
            'F': [raw/r[1] for r in refs if r[7] == 'SKYFLAT']}


def names(root, original):
    return {k: [root/f'{NAMES[k]}_{i+1:05}.fits' for i in range(len(files))]
            for k, files in original.items()}


def checked_section(original, kept):
    a, h = fits.getdata(original, header=True)
    b, g = fits.getdata(kept, header=True)
    assert a.shape == (1024, 1024) and g['BITPIX'] == -32
    np.testing.assert_array_equal(b, a[1:-1])
    assert g['BMGRID'] == '1024,1024,0,1,1,2'
    for k in ('DATE-OBS', 'EXPTIME', 'INSTRUME', 'FILTER', 'BMGAIN1', 'BMGAIN2', 'BMGAIN3', 'BMGAIN4',
              'CONFMODE', 'CCDSUM', 'OBSTYPE', 'RDNOISE', 'MAXLIN', 'SATURATE'):
        if k in h:
            assert h[k] == g[k], k
    if 'CTYPE1' in h:
        for k in ('CTYPE1', 'CTYPE2', 'CRVAL1', 'CRVAL2', 'CRPIX1'):
            assert g[k] == h[k], k
        assert g['CRPIX2'] == h['CRPIX2']-1
        points = np.array([[0, 0], [1023, 1021], [511.5, 510.5]])
        np.testing.assert_allclose(WCS(g, fix=False).all_pix2world(points, 0),
                                   WCS(h, fix=False).all_pix2world(points+[0, 1], 0), atol=1e-9, rtol=0)


def assemble(cli, original, root, audit=True, edge=0):
    """Use a fresh private staging set. Read only the original archive bytes."""
    root.mkdir()
    dest = root/'detector'
    dest.mkdir()
    converted = names(dest, original)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        staged = []
        for source, output in zip(paths(original), paths(converted), strict=True):
            copy = Path(tmp)/(output.stem+'.fits.fz')
            shutil.copyfile(source, copy)
            copy.chmod(0o400)
            assert sha(source) == sha(copy)
            staged.append(copy)
        cmd = [cli, 'batch', dest, '{name}.fits', '--', *staged]
        timing = timed(root/'decode.log', root, cmd)
        assert list(map(sha, staged)) == list(map(sha, paths(original)))
    assert set(dest.iterdir()) == set(paths(converted))
    images = []
    for src, out in zip(paths(original), paths(converted), strict=True):
        if audit:
            compare(src, out)
        out.chmod(0o400)
        images.append(sha(out))
    data = dict(cli=sha(cli), inputs=list(map(sha, paths(original))), outputs=images,
                exact=audit, timing=timing, storage=footprint(dest))
    data['edge'] = edge
    assert edge in (0, 1)
    if edge:
        # Derive the permitted margins again, this time on the decoded files.
        assert audit and edge_rows(master(converted['F'])-master(converted['B']), True) == edge
        field = root/'section'
        field.mkdir()
        selected = names(field, original)
        cmd = [cli, 'batch', field, '{name}.fits', 'trimsec=0,1,0,1', '--', *paths(converted)]
        time = timed(root/'section.log', root, cmd)
        assert set(field.iterdir()) == set(paths(selected))
        for full, target in zip(paths(converted), paths(selected), strict=True):
            checked_section(full, target)
            target.chmod(0o400)
        assert list(map(sha, paths(converted))) == images
        data['section'] = dict(timing=time, storage=footprint(field), outputs=list(map(sha, paths(selected))))
        converted = selected
    write(root/'images.json', data)
    return converted, data


def reopen(cli, original, root, edge=0):
    data = json.loads((root/'images.json').read_bytes())
    converted = names(root/'detector', original)
    assert data['exact'] and data['cli'] == sha(cli)
    assert data['inputs'] == list(map(sha, paths(original)))
    assert data['outputs'] == list(map(sha, paths(converted)))
    assert edge in (0, 1) and data['edge'] == edge and ('section' in data) == bool(edge)
    if edge:
        converted = names(root/'section', original)
        assert data['section']['outputs'] == list(map(sha, paths(converted)))
    return converted


def check_positions(folder, rows, split, receipts):
    pos = json.loads((folder/'positions.json').read_bytes())
    scores = json.loads((folder/'metrics.json').read_bytes())
    assert scores['positions'] == sha(folder/'positions.json')
    assert scores['sources'] == list(map(sha, receipts)) and scores['split'] == split
    assert [r['id'] for r in pos['frames']] == [r[0] for r in rows]
    assert scores['edge'] == pos['edge'] and pos['edge'] in (0, 1)
    assert scores['failures'] == pos['failures']
    assert scores['failed_frames'] == len({i for i, _ in pos['failures']})
    return pos


def selections(group, pos):
    for case, ids in subsets(len(group['L'])).items():
        lights = [group['L'][i] for i in ids]
        frames = [pos['frames'][i] for i in ids]
        yield case, frames, dict(group, L=lights)


def audit(cli, siril, original, pos, root):
    converted, data = assemble(cli, original, root/'assembly', edge=pos['edge'])
    print(len(data['outputs']), 'complete active detector and metadata comparisons', flush=True)
    for case, frames, group in selections(converted, pos):
        folder = root/case
        folder.mkdir()
        attempts = reports(cli, group, frames, pos['failures'], folder/'reports')
        for engine in ('blood', 'siril'):
            # Compare unassisted calibration and mean with no track at all.
            reduce(cli, siril, group, folder/('unaligned-'+engine), engine, None, warm=True)
        if 'blocked' in attempts:
            print(case, attempts['blocked'], flush=True)
        else:
            print(case, attempts['methods']['utc_refined'], flush=True)
    reopen(cli, original, root/'assembly', pos['edge'])


def script_hashes():
    modules = ('sinistro_workflow', 'sinistro_trial', 'sinistro_cli', 'sinistro_reference',
               'sinistro_quality', 'sinistro_positions', 'sinistro_recovery', 'sinistro_sky', 'sinistro_plate',
               'sinistro', 'dslr', 'dslr_registration', 'dslr_night', 'paired_recovery', 'lco', 'apophis_motion',
               'apophis_bench', 'apophis_means', 'apophis_quality', 'flip_siril')
    return {k: sha(Path(__file__).with_name(k+'.py')) for k in modules}


def lock(cli, siril, group, folder, pos):
    return dict(blood=sha(cli), siril=sha(siril), inputs=list(map(sha, paths(group))),
                scripts=script_hashes(), positions=sha(pos/'positions.json'),
                source_metrics=sha(pos/'metrics.json'), motion=sha(folder/'reports/motion.json'))


def outcome(results):
    assert len(results) == 6
    measured = results[1:]
    successes = [r for r in measured if r['produced']]
    result = dict(warm=results[0], trials=measured, completed=len(successes),
                  distinct_pixels=len({s['pixels'] for s in results if s['produced']}))
    # No timing advantage for failures. Retain their full measurements.
    if len(successes) == 5 and results[0]['produced'] and result['distinct_pixels'] == 1:
        for label in ('rss', 'startup_to_reopen', 'logical', 'allocated'):
            values = [r['storage'][label] if label in ('logical', 'allocated') else r[label]
                      for r in measured]
            result[label] = [min(values), float(np.median(values)), max(values)]
    return result


def paired(cli, siril, group, frames, pos, folder, tracked=True):
    record = json.loads((folder/'reports/motion.json').read_bytes())
    assert record['cli'] == sha(cli)
    assert record['ids'] == [r['id'] for r in frames]
    option = None
    if tracked:
        if 'blocked' in record:
            print('Cannot start tracked reduction', record['blocked'], flush=True)
            return
        option = record['methods']['utc_refined']['option']
    dest = folder/('tracked' if tracked else 'unaligned')
    dest.mkdir(exist_ok=True)
    receipt = dest/'lock.json'
    fixed = lock(cli, siril, group, folder, pos)
    if not receipt.exists():
        write(receipt, fixed)
    assert json.loads(receipt.read_bytes()) == fixed
    results = {'blood': [], 'siril': []}
    for i in range(6):
        label = 'warm' if not i else str(i)
        trial = dest/label
        trial.mkdir(exist_ok=True)
        for engine in (('blood', 'siril') if i % 2 else ('siril', 'blood')):
            assert fixed == lock(cli, siril, group, folder, pos)
            out = trial/engine
            if (out/'result.json').is_file():
                run = json.loads((out/'result.json').read_bytes())
                if run['produced'] and not i:
                    assert sha(out/'average.fit') == run['sha256']
            else:
                assert not out.exists(), 'Preserve the interrupted attempt'
                print(folder.name, dest.name, label, engine, flush=True)
                run = reduce(cli, siril, group, out, engine, option, warm=not i)
            assert run['option'] == option
            results[engine].append(run)
    assert fixed == lock(cli, siril, group, folder, pos)
    report = {name: outcome(r) for name, r in results.items()}
    for name, entries in report.items():
        print(name, entries['completed'], entries.get('startup_to_reopen'), flush=True)
    if not (dest/'paired.json').exists():
        write(dest/'paired.json', report)
    assert json.loads((dest/'paired.json').read_bytes()) == report
    return report


def protocol(a):
    return dict(cli=sha(a.cli), siril=sha(a.siril), scripts=script_hashes(),
                positions=sha(a.positions/'positions.json'), metrics=sha(a.positions/'metrics.json'),
                lights=sha(a.lights), calibrations=sha(a.calibrations), split=a.split)


def audit_state(root, count):
    # A recorded refusal completes an attempt. A missing report never does.
    files = ['protocol.json', 'assembly/images.json']
    for case in subsets(count):
        report = f'{case}/reports/motion.json'
        files.append(report)
        for engine in ('blood', 'siril'):
            files.append(f'{case}/unaligned-{engine}/result.json')
        motion = json.loads((root/report).read_bytes())
        for method, result in motion['methods'].items():
            if 'csv' in result:
                assert method in ('ordinal_constant', 'ordinal_refined', 'utc_constant', 'utc_refined')
                path = f'{case}/reports/track-{method}.csv'
                assert sha(root/path) == result['csv']
                files.append(path)
    return {f: sha(root/f) for f in files}


def require_audit(root, count):
    receipt = json.loads((root/'complete.json').read_bytes())
    assert receipt == audit_state(root, count), 'Changed motion or calibration record'


def verify_pairs(a, group, folder):
    motion = json.loads((folder/'reports/motion.json').read_bytes())
    cases = ['unaligned'] if 'blocked' in motion else ['unaligned', 'tracked']
    expected = lock(a.cli, a.siril, group, folder, a.positions)
    for name in cases:
        dest = folder/name
        assert expected == json.loads((dest/'lock.json').read_bytes())
        option = None if name == 'unaligned' else motion['methods']['utc_refined']['option']
        summary = json.loads((dest/'paired.json').read_bytes())
        for engine in ('blood', 'siril'):
            runs = [json.loads((dest/key/engine/'result.json').read_bytes())
                    for key in ('warm','1','2','3','4','5')]
            assert all(row['option'] == option for row in runs)
            assert outcome(runs) == summary[engine]
            if runs[0]['produced']:
                assert sha(dest/'warm'/engine/'average.fit') == runs[0]['sha256']


def execute(a):
    rows, refs, receipt = inventory(a.raw, a.split, a.lights, a.calibrations)
    original = sources(a.raw, rows, refs)
    pos = check_positions(a.positions, rows, a.split, [a.lights, a.calibrations])
    fixed = protocol(a)
    if a.action == 'audit':
        a.root.mkdir()
        write(a.root/'protocol.json', fixed)
        audit(a.cli, a.siril, original, pos, a.root)
    else:
        assert json.loads((a.root/'protocol.json').read_bytes()) == fixed
        require_audit(a.root, len(rows))
        all_inputs = reopen(a.cli, original, a.root/'assembly', pos['edge'])
        for case, frames, group in selections(all_inputs, pos):
            folder = a.root/case
            if a.action in ('quality', 'recovery'):
                verify_pairs(a, group, folder)
            if a.action == 'paired':
                for tracking in (False, True):
                    paired(a.cli, a.siril, group, frames, a.positions, folder, tracking)
            elif a.action == 'quality':
                from sinistro_quality import compare_case
                compare_case(group, frames, pos, folder)
            elif a.action == 'recovery':
                from sinistro_recovery import interrupt_case
                interrupt_case(a.cli, a.siril, group, folder)
        reopen(a.cli, original, a.root/'assembly', pos['edge'])
    verify(a.raw, rows+refs, receipt)
    assert protocol(a) == fixed
    if a.action == 'audit':
        write(a.root/'complete.json', audit_state(a.root, len(rows)))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('action', choices=['audit', 'paired', 'quality', 'recovery'])
    for k in ('cli', 'siril', 'raw', 'lights', 'calibrations', 'positions', 'root'):
        arg.add_argument(k, type=lambda s: Path(s).resolve())
    arg.add_argument('--split', choices=['development', 'validation', 'mk'], default='development')
    execute(arg.parse_args())
