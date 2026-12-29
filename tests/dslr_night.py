"""Private, paired Canon DSLR reductions for BM-037 and BM-128 to BM-130.

Use the original directory layout and the observing log described in
tracking/m31.md. Each job writes in a fresh directory. Timing excludes
staging the identical read-only test copies and independent verification.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

from astropy.io import fits
import numpy as np
import rawpy

import dslr_positions as positions
import dslr_registration as detector
from dslr import M17, sha
from flip_siril import write
import m17

BAD = (4450, 4454, 4457)
NORTH = (*range(4445, 4470), *range(4478, 4491), *range(4493, 4502))
GROUPS = dict(bias=range(9037, 9047), dark=(*range(4470, 4475), *range(4502, 4511)),
              flat=range(4513, 4527), light=[k for k in NORTH if k not in BAD], excluded=BAD)
SETTINGS = ['requires 1.4.0', 'setcpu 1', 'set32bits', 'set debayer.interpolation=8']
STACK = ['load light_00001.fit', 'setref light 1',
         'register light -transf=similarity -interp=linear',
         'stack r_light mean none -nonorm -out=average', 'load average.fit']


def basename(k):
    return f'IMG_{k:04}.CR2'


def expected_duration(name):
    # The observer had already excluded these interrupted exposures.
    return {'IMG_4450.CR2': 39, 'IMG_4454.CR2': 5}.get(name, 300)


def sample(raw, biases):
    sources = {}
    for key, group in GROUPS.items():
        parent = biases if key == 'bias' else raw
        sources[key] = [parent / basename(k) for k in group]
    assert list(map(len, sources.values())) == [10, 14, 14, 44, 3]
    assert len({p.name for p in paths(sources)}) == 85
    return sources


def paths(sources):
    return [p for group in sources.values() for p in group]


def roles(sources):
    assert set(sources) == {'bias', 'dark', 'flat', 'light'}
    return ''.join(k[0].upper() * len(v) for k, v in sources.items())


def describe(sources):
    inputs = paths(sources)
    missing = [p.name for p in inputs if not p.is_file()]
    if missing:
        raise FileNotFoundError(f"Missing DSLR originals {missing}")
    cmd = ['exiftool', '-j', '-n', '-FileName', '-Model', '-ISO', '-ExposureTime',
           '-DateTimeOriginal', *inputs]
    info = json.loads(subprocess.check_output(cmd, timeout=120))
    assert len(info) == 85
    meta = {r['FileName']: r for r in info}
    shared = {r['FileName']: r['sha256'] for r in M17 if r['role'] == 'bias' and r['ISO'] == 200}
    assert len(shared) == 10
    manifest = []
    incompatible = []
    for key, files in sources.items():
        for p in files:
            r = meta[p.name]
            iso, sec = r['ISO'], r['ExposureTime']
            date = r['DateTimeOriginal']
            digest = sha(p)
            if key == 'bias':
                assert digest == shared[p.name]
            timed = key in ('light', 'dark', 'excluded')
            expected_iso = 1600 if timed else 200
            if (r['Model'] != 'Canon EOS 5D Mark II' or iso != expected_iso or sec <= 0
                    or (timed and sec != (expected_duration(p.name) if key == "excluded" else 300))
                    or (key != 'bias' and date[:10] not in ('2011:09:03', '2011:09:04'))):
                incompatible.append(p.name)
            manifest.append(dict(name=p.name, role=key, iso=iso, seconds=sec, local=date,
                                 camera=r['Model'], sha256=digest, bytes=p.stat().st_size))
    return manifest, incompatible


def checked(sources, manifest):
    expected = [(r['name'], r['sha256']) for r in manifest]
    assert [(p.name, sha(p)) for p in paths(sources)] == expected


def accepted(sources):
    assert [p.name for p in sources['excluded']] == [basename(k) for k in BAD]
    return {k: v for k, v in sources.items() if k != 'excluded'}


def tiles(trim, sources):
    return {key: [trim / (p.stem+'.fits') for p in group] for key, group in sources.items()}


def verify_trim(original, processed, siril=False):
    for group, paths_in in original.items():
        for src, dst in zip(paths_in, processed[group], strict=True):
            with rawpy.imread(str(src)) as sensor:
                assert sensor.raw_image.shape == (3804, 5792)
                phase = sensor.raw_colors[56:58, 168:170]
                assert ''.join(chr(sensor.color_desc[k]) for k in phase.flat) == 'GBRG'
                np.testing.assert_array_equal(sensor.raw_image[56:3800, 168:5784], m17.image(dst))
            if not siril:
                h = fits.getheader(dst)
                assert h['ROWORDER'] == 'TOP-DOWN' and h['BAYERPAT'] == 'GBRG'
                assert h['ISOSPEED'] == (200 if group in ('flat', 'bias') else 1600)
                assert 'DATE-OBS' not in h
                if group in ('dark', 'light', 'excluded'):
                    assert h['EXPTIME'] == (expected_duration(src.name) if group == 'excluded' else 300)


def prepare(cli, root, sources):
    trim = root/'trim'
    trim.mkdir()
    m17.run(root, 'batch', [cli, 'batch', trim, '{name}.fits', 'trimsec', '--', *paths(sources)])
    all_files = tiles(trim, sources)
    verify_trim(sources, all_files)
    if 'excluded' in sources:
        by_name = {p.stem: p for key in ('light', 'excluded') for p in all_files[key]}
        lights = [by_name[Path(basename(k)).stem] for k in NORTH]
        with (root/'quality.csv').open('xb') as f:
            subprocess.run([cli, 'quality', *lights], stdout=f, cwd=root, check=True, timeout=600)
        assert len((root/'quality.csv').read_bytes().splitlines()) == len(lights)+1
        del all_files['excluded']
    report = root/'registration.csv'
    with report.open('xb') as f:
        subprocess.run([cli, 'registration', 'similarity', '--roles='+roles(all_files), *paths(all_files)],
                       stdout=f, cwd=root, check=True, timeout=1200)
    return all_files, report


def preprocessing(sources):
    recipe = SETTINGS.copy()
    for role in sources:
        recipe += ['cd '+role, 'convert '+role+' -out=../work', 'cd ../work',
                   'seqcrop '+role+' 10 4 5616 3744 -prefix=trim_', 'cd ..']
    return recipe + ['cd work', 'stack trim_bias median -nonorm -out=bias_m',
                     'stack trim_dark median -nonorm -out=dark_m',
                     'calibrate trim_flat -bias=bias_m.fit -cfa',
                     'stack pp_trim_flat median -nonorm -out=flat_m',
                     'calibrate trim_light -dark=dark_m.fit -flat=flat_m.fit -cfa -debayer']


def siril_cmd(siril, folder, recipe):
    script = folder/'recipe.ssf'
    config = folder/'settings.cfg'
    script.write_text('\n'.join(recipe)+'\n')
    config.touch(exist_ok=False)
    return [siril, '-d', folder, '-i', config, '-s', script]


def footprint(folder):
    files = [p for p in folder.rglob('*') if p.is_file() and not p.is_symlink()]
    return dict(logical=sum(p.stat().st_size for p in files),
                allocated=sum(p.stat().st_blocks * 512 for p in files), files=len(files))


def timed(log, cwd, cmd):
    start = time.monotonic()
    with log.open('xb') as f:
        proc = subprocess.run(['/usr/bin/time', '-l', *cmd], cwd=cwd, stdout=f,
                              stderr=subprocess.STDOUT, timeout=3600)
    seconds = time.monotonic() - start
    text = log.read_text(errors='replace')
    rss = re.findall(r'(\d+)\s+maximum resident set size', text)
    record = dict(seconds=seconds, peak_rss=int(rss[-1]) if rss else None, exit=proc.returncode)
    write(log.with_suffix('.json'), record)
    print(log.name, record, flush=True)
    proc.check_returncode()
    assert rss
    return record


def copies(sources, stage):
    staged = {}
    for key, group in sources.items():
        assert key in ('bias', 'dark', 'flat', 'light')
        (stage/key).mkdir()
        staged[key] = []
        for p in group:
            assert re.fullmatch(r'IMG_[0-9]{4}\.CR2', p.name)
            dst = stage/key/p.name
            shutil.copyfile(p, dst)
            dst.chmod(0o400)
            assert sha(dst) == sha(p)
            staged[key].append(dst)
    return staged


def identity(path):
    data, h = fits.getdata(path, header=True)
    assert h['BITPIX'] == -32 and data.shape == (3, 3744, 5616) and np.isfinite(data).all()
    return dict(order=h['ROWORDER'], sha256=sha(path),
                pixels=hashlib.sha256(data.tobytes()).hexdigest(),
                negatives=int(np.count_nonzero(data < 0)), zeros=int(np.count_nonzero(data == 0)))


def reduce(cli, siril, sources, result, engine, warm=False):
    result.mkdir()
    n = len(sources['light'])
    steps = []
    with tempfile.TemporaryDirectory(dir=result) as tmp:
        tmp = Path(tmp)
        stage, out = tmp/'source', tmp/'out'
        stage.mkdir()
        out.mkdir()
        group = copies(sources, stage)
        (stage/'work').mkdir()
        work = stage/'work'
        before = [sha(p) for p in paths(group)]
        if engine == 'blood':
            files = tiles(work, group)
            commands = [
                [cli, 'batch', work, '{name}.fits', 'trimsec', '--', *paths(group)],
                [cli, 'calibrate', roles(group), 'mean', out/'average.fit', '--similarity', *paths(files)],
                [cli, 'info', out/'average.fit']]
            for label, cmd in zip(('decode', 'stack', 'reopen'), commands, strict=True):
                steps.append(timed(result/(label+'.log'), stage, cmd))
            if warm:
                verify_trim(group, files)
            first, second = footprint(work), footprint(out)
            storage = {k: first[k]+second[k] for k in first}
            assert [sha(p) for p in paths(group)] == before
            overhead = 0.
        else:
            assert engine == 'siril'
            cmd = siril_cmd(siril, stage, preprocessing(group))
            steps.append(timed(result/'calibrate.log', stage, cmd))
            first = footprint(work)
            images = sorted(work.glob('pp_trim_light_*.fit'))
            assert len(images) == n
            if warm:
                crops = {k: sorted(work.glob(f'trim_{k}_*.fit')) for k in group}
                verify_trim(group, crops, True)
            assert [sha(p) for p in paths(group)] == before
            # Rotate scratch sets between the two Siril invocations. Keep
            # calibrated RGB as the only input to the second stage.
            start = time.monotonic()
            for i, p in enumerate(images, 1):
                assert p.name == f'pp_trim_light_{i:05}.fit'
                p.rename(out/f'light_{i:05}.fit')
            shutil.rmtree(work)
            overhead = time.monotonic()-start
            cmd = siril_cmd(siril, out, SETTINGS + STACK)
            steps.append(timed(result/'register.log', out, cmd))
            second = footprint(out)
            storage = {k: max(first[k], second[k]) for k in first}
            log = (result/'register.log').read_text(errors='replace')
            sequence = out/'light_.seq'
            shutil.copyfile(sequence, result/'light_.seq')
            flags = [int(s.split()[2]) for s in sequence.read_text().splitlines() if s.startswith('I ')]
            assert flags == [1]*n, ('Omitted input', flags)
            assert len(list(out.glob('r_light_*.fit'))) == n
            assert re.search(rf'\b{n} images have been stacked', log)
            assert 'Not using rejection for stacking' in log
            for key, value in [('Pixel combination', 'average'), ('Input normalization', 'none'),
                               ('Output normalization', 'disabled'), ('Pixel rejection', 'none')]:
                assert re.search(key+r' [ .]+ '+value+r'\b', log)
            first_map = [s for s in sequence.read_text().splitlines() if s.startswith('R1 ')]
            assert len(first_map) == n
            np.testing.assert_array_equal(np.fromstring(first_map[0].split(' H ')[1], sep=' '),
                                          np.eye(3).ravel())
            assert [sha(p) for p in paths(group)] == before
        master = out/'average.fit'
        product = identity(master)
        assert product['order'] == ('TOP-DOWN' if engine == 'blood' else 'BOTTOM-UP')
        summary = dict(steps=steps, rss=max(r['peak_rss'] for r in steps),
                       startup_to_reopen=sum(r['seconds'] for r in steps)+overhead,
                       handoff_seconds=overhead, process_launches=len(steps),
                       largest_stage=storage, first=first, second=second, **product)
        if warm:
            master.rename(result/'average.fit')
        write(result/'result.json', summary)
    return summary


def paired(cli, siril, sources, root):
    root.mkdir(exist_ok=True)
    identity = dict(cli=sha(cli), siril=sha(siril),
                    recipe=sha(Path(__file__)), inputs=[sha(p) for p in paths(sources)])
    receipt = root/'inputs.json'
    if receipt.exists():
        assert json.loads(receipt.read_text()) == identity
    else:
        write(receipt, identity)
    for k in range(6):
        label = 'warm' if k == 0 else str(k)
        folder = root/label
        folder.mkdir(exist_ok=True)
        for engine in (('blood', 'siril') if k % 2 else ('siril', 'blood')):
            destination = folder/engine
            assert identity['recipe'] == sha(Path(__file__))
            assert identity[engine if engine == 'siril' else 'cli'] == sha(siril if engine == 'siril' else cli)
            if (destination/'result.json').is_file():
                assert (k != 0 or sha(destination/'average.fit') ==
                        json.loads((destination/'result.json').read_text())['sha256'])
                continue
            assert not destination.exists(), 'Preserve the interrupted attempt before retry'
            print('Starting', label, engine, flush=True)
            assert identity['inputs'] == [sha(p) for p in paths(sources)]
            reduce(cli, siril, sources, destination, engine, k == 0)
    assert identity['cli'] == sha(cli) and identity['siril'] == sha(siril)
    assert identity['inputs'] == [sha(p) for p in paths(sources)]
    report = {}
    for engine in ('blood', 'siril'):
        stats = [json.loads((root/name/engine/'result.json').read_text())
                 for name in ('warm', '1', '2', '3', '4', '5')]
        record = dict(warm=stats[0], trials=stats[1:],
                      distinct_pixels=len({s['pixels'] for s in stats}))
        for label in ('rss', 'startup_to_reopen', 'logical', 'allocated'):
            values = [r['largest_stage'][label] if label in ('logical', 'allocated') else r[label]
                      for r in stats[1:]]
            record[label] = [min(values), sorted(values)[2], max(values)]
            print(engine, label, record[label])
        report[engine] = record
    write(root/'paired.json', report)
    assert all(v['distinct_pixels'] == 1 for v in report.values()), 'Record all differences'


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('stage', choices=['inventory', 'geometry', 'paired', 'check'])
    for name in ('cli', 'siril', 'raw', 'biases', 'out'):
        arg.add_argument(name, type=Path)
    opt = arg.parse_args()
    cli, siril, raw, biases, root = (p.resolve() for p in
                                     (opt.cli, opt.siril, opt.raw, opt.biases, opt.out))
    sources = sample(raw, biases)
    manifest_path = root/'inputs.json'
    if opt.stage == 'inventory':
        root.mkdir()
        manifest, wrong = describe(sources)
        write(manifest_path, manifest)
        write(root/'setup.json', dict(cli=sha(cli), siril=sha(siril), incompatible=wrong))
        print('Inputs', len(manifest), 'incompatible', wrong, 'manifest', sha(manifest_path))
        assert not wrong
        return
    manifest = json.loads(manifest_path.read_text())
    setup = json.loads((root/'setup.json').read_text())
    assert setup == dict(cli=sha(cli), siril=sha(siril), incompatible=[])
    checked(sources, manifest)
    try:
        if opt.stage == 'geometry':
            study = root/'geometry'
            study.mkdir()
            positions.control(cli, siril, study/'control')
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                folder = Path(tmp)
                groups, report = prepare(cli, folder, sources)
                for name in ('quality.csv', 'registration.csv'):
                    shutil.copyfile(folder/name, study/name)
                detector.read_report(report, len(groups['light']))
                # Retain derived measurements even if a gate fails.
                try:
                    positions.experiment(cli, siril, folder, groups, report)
                finally:
                    for p in folder.iterdir():
                        if p.is_file() and p.suffix in ('.csv', '.json', '.seq', '.log'):
                            shutil.copyfile(p, study/p.name)
        elif opt.stage == 'paired':
            paired(cli, siril, accepted(sources), root/'pairs')
        else:
            import dslr_quality
            warm = root/'pairs/warm'
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                groups, report = prepare(cli, Path(tmp), sources)
                assert report.read_bytes() == (root/'geometry/registration.csv').read_bytes()
                models = detector.read_report(report, len(groups['light']))
                rgb = detector.reconstruct(groups, models, warm/'blood/average.fit')
                write(root/'reconstruction.json', rgb)
                dslr_quality.measure(groups, root/'geometry', warm, root)
                assert not any(c['over_one'] for c in rgb['channels'].values())
    finally:
        checked(sources, manifest)
        print('Verified 85 source hashes', flush=True)


if __name__ == '__main__':
    main()
