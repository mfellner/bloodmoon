"""Matched 2024 ON detector reductions, after separate conversion and identity checks."""
from contextlib import contextmanager
import csv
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

from apophis_bench import commands, measure as psf_measurement, sequence
from apophis_means import applied
from apophis_motion import assess, HEADER, rate, truth
from apophis_positions import stats
from dslr import sha
from dslr_night import footprint, paths, siril_cmd
from flip_siril import write
from paired_recovery import timed

NAMES = dict(L='light', B='bias', F='flat')
MASTERS = '--masters=median:median:median'


def roles(group):
    assert list(group) == list(NAMES)
    return ''.join(k*len(g) for k, g in group.items())


def endpoints(frames, failures):
    """Only vetted first and last image centroids may supply marks."""
    bad = {i for i, _ in failures}
    ends = [frames[0], frames[-1]]
    if any(f['id'] in bad or not isinstance(f.get('target'), dict) for f in ends):
        return None
    return np.rint([[p['target'][k] for k in ('x', 'y')] for p in ends]).astype(int)


def reports(cli, group, frames, failures, folder):
    folder.mkdir()
    assert len(group['L']) == len(frames) >= 3
    frame_ids = [r['id'] for r in frames]
    refused = [v for v in failures if v[0] in frame_ids]
    out = dict(cli=sha(cli), ids=frame_ids, reference_failures=refused, methods={})
    marks = endpoints(frames, refused)
    if marks is None:
        out['blocked'] = 'unverified endpoint'
        write(folder/'motion.json', out)
        return out
    out['marks'] = marks.tolist()
    times = np.array([r['seconds'] if 'seconds' in r else np.nan for r in frames])
    assert times[0] == 0 and times[-1] > 0
    complete = all(isinstance(p.get('target'), dict) for p in frames)
    if complete:
        pos, _ = truth(frames)
        sig = np.array([r['target']['sigma'] for r in frames])
        out['reference_error'] = stats(np.hypot(sig[0], sig[1:-1]))
    for utc, refine in ((False, False), (False, True), (True, False), (True, True)):
        name = ('utc' if utc else 'ordinal')+('_refined' if refine else '_constant')
        scale = times/60 if utc else np.arange(len(frames))
        velocity = rate(marks, scale[-1], utc)
        values = velocity+([str(x) for x in marks[0]] if refine else [])
        flag = ('--track-utc=' if utc else '--track=')+','.join(values)
        cmd = [cli, 'registration', flag, '--roles='+roles(group), MASTERS, *paths(group)]
        try:
            p = subprocess.run(cmd, cwd=folder, capture_output=True, timeout=600)
        except subprocess.TimeoutExpired as exc:
            (folder/(name+'.log')).write_bytes(exc.stderr or b'')
            (folder/(name+'.partial')).write_bytes(exc.stdout or b'')
            write(folder/'interrupted.json', dict(method=name, timeout=600, previous=out))
            raise
        (folder/(name+'.log')).write_bytes(p.stderr)
        item = dict(option=flag, status=p.returncode, passed=False)
        out['methods'][name] = item
        if p.returncode:
            assert not p.stdout
            match = re.search(rb'Light (\d+) ', p.stderr)
            if match:
                item['failed_light'] = int(match[1])
            item['target_error'] = b'target' in p.stderr.lower()
        else:
            (folder/('track-'+name+'.csv')).write_bytes(p.stdout)
            rows = list(csv.DictReader(p.stdout.decode('ascii').splitlines()))
            assert len(rows) == len(frames) and list(rows[0]) == HEADER.split(',')
            item['csv'] = hashlib.sha256(p.stdout).hexdigest()
            if complete:
                unit = 'utc_minute' if utc else 'light'
                item.update(assess(p.stdout, pos, scale, unit, marks, velocity, refine))
                item['passed'] = item['passed'] and not refused
        print(name, item['status'], item.get('failed_light', ''), item['passed'], flush=True)
    write(folder/'motion.json', out)
    return out


def offsets(folder, attempt):
    return applied(folder, 'track', attempt)


def stage(folder, sources):
    group = {}
    for key, series in sources.items():
        dest = []
        for i, source in enumerate(series, 1):
            p = folder/f'{NAMES[key]}_{i:05}.fit'
            shutil.copyfile(source, p)
            p.chmod(0o400)
            assert sha(source) == sha(p)
            dest.append(p)
        group[key] = dest
    return group


def prepare(group, option):
    lines = ['requires 1.4.0', 'setcpu 1', 'set32bits',
             'stack bias median -nonorm -out=bias_m',
             'calibrate flat -bias=bias_m.fit',
             'stack pp_flat median -nonorm -out=flat_m',
             'calibrate light -bias=bias_m.fit -flat=flat_m.fit']
    if option:
        # Construct boxes using only the two marks, clocks and image heights.
        locations, _ = commands(group['L'], option)
        lines += [s.replace('load light_', 'load pp_light_') for s in locations]
    else:
        lines += ['stack pp_light mean none -nonorm -out=average', 'load average.fit']
    return lines


def check_stack(log, count):
    assert 'Script execution finished successfully' in log
    assert re.search(rf'\b{count} images have been stacked', log)
    assert 'Not using rejection for stacking' in log
    for key, value in [('Pixel combination', 'average'), ('Input normalization', 'none'),
                       ('Output normalization', 'disabled'), ('Pixel rejection', 'none')]:
        assert re.search(key+r' [ .]+ '+value+r'\b', log)


def chart(folder, dest, calibrated, steps, result, siril):
    log = (dest/'run.log').read_text(errors='replace')
    assert 'Script execution finished successfully' in log
    n = len(calibrated)
    height = fits.getheader(calibrated[0])['NAXIS2']
    xy, missing = psf_measurement(log, height, n)
    if xy is None:
        result.update(missing=missing or list(range(1, n+1)), failure='psf')
        return
    assert np.isfinite(xy).all() and xy.shape == (n, 2)
    result['psf'] = xy.tolist()
    # Do not edit the sequence generated by Siril. Save it, then create the
    # assisted transforms in a new file in this run's private directory.
    path = folder/'pp_light_.seq'
    if path.exists():
        path.rename(dest/'calibrated.seq')
    with path.open('x') as out:
        out.write(sequence(xy-xy[0]).replace("S 'move_'", "S 'pp_light_'"))
    shutil.copyfile(path, dest/'assisted.seq')
    second = ['requires 1.4.0', 'setcpu 1', 'set32bits',
              'seqapplyreg pp_light -interp=linear -framing=current',
              'stack r_pp_light mean none -nonorm -out=average', 'load average.fit']
    script = folder/'integrate.ssf'
    script.write_text('\n'.join(second)+'\n')
    cmd = [siril, '-d', folder, '-i', folder/'settings.cfg', '-s', script]
    steps.append(timed(dest/'integrate.log', folder, cmd))


@contextmanager
def scratch(result, record):
    """Retain the evidence of an aborted attempt, apart from staged input copies."""
    with tempfile.TemporaryDirectory(dir=result) as tmp:
        folder = Path(tmp)
        try:
            yield folder
        except BaseException as exc:
            # Logs and timed stages already live outside the temporary directory.
            # Do not let an incomplete run be mistaken for a resumable result.
            write(result/'aborted.json', dict(reason=type(exc).__name__, progress=record))
            saved = result/'aborted'
            saved.mkdir()
            for item in folder.iterdir():
                if item.is_file() and not re.fullmatch(r'(light|bias|flat)_\d{5}\.fit', item.name):
                    item.rename(saved/item.name)
            raise


def reduce(cli, siril, sources, result, engine, option, warm=False):
    """Time one isolated reduction from identical read-only detector images."""
    assert engine in ('blood', 'siril')
    result.mkdir()
    record = dict(produced=False, option=option, assisted=bool(engine == 'siril' and option))
    with scratch(result, record) as folder:
        group = stage(folder, sources)
        before = list(map(sha, paths(group)))
        initial = footprint(folder)
        master = folder/'average.fit'
        shape = fits.getheader(group['L'][0])
        steps = []
        record.update(steps=steps, initial=initial)
        count = len(group['L'])
        start = time.perf_counter()
        try:
            if engine == 'blood':
                flags = [option] if option else []
                cmd = [cli, 'calibrate', roles(group), 'mean', master, MASTERS, *flags, *paths(group)]
                steps.append(timed(result/'run.log', folder, cmd))
                steps.append(timed(result/'reopen.log', folder, [cli, 'info', master]))
            else:
                cmd = siril_cmd(siril, folder, prepare(group, option))
                steps.append(timed(result/'run.log', folder, cmd))
                if option:
                    calibrated = sorted(folder.glob('pp_light_*.fit'))
                    assert len(calibrated) == count
                    chart(folder, result, calibrated, steps, record, siril)
        except subprocess.CalledProcessError as e:
            record['failure'] = 'process'
            last = 'run' if not steps else 'reopen' if engine == 'blood' else 'integrate'
            item = json.loads((result/(last+'.json')).read_bytes())
            assert item['exit'] == e.returncode
            steps.append(item)
        record['startup_to_reopen'] = time.perf_counter()-start
        record['rss'] = max((s['peak_rss'] or 0) for s in steps)
        record['launches'] = len(steps)
        after = footprint(folder)
        record['storage'] = {k: after[k]-initial[k] for k in initial}
        assert list(map(sha, paths(group))) == before
        if 'failure' not in record:
            if engine == 'siril':
                last = 'integrate' if option else 'run'
                check_stack((result/(last+'.log')).read_text(errors='replace'), count)
                assert len(list(folder.glob('pp_light_*.fit'))) == count
                if option:
                    assert len(list(folder.glob('r_pp_light_*.fit'))) == count
            image, header = fits.getdata(master, header=True)
            assert header['BITPIX'] == -32 and image.shape == (shape['NAXIS2'], shape['NAXIS1'])
            assert np.isfinite(image).all()
            record.update(produced=True, sha256=sha(master), negative=int((image < 0.).sum()),
                          pixels=hashlib.sha256(image.astype('<f4').tobytes()).hexdigest(),
                          size=master.stat().st_size, order=header.get('ROWORDER'),
                          celestial_wcs='CTYPE1' in header or 'CTYPE2' in header)
        else:
            record['published_despite_failure'] = master.exists()
        if warm:
            for name in ('recipe.ssf', 'integrate.ssf', 'average.fit', 'bias_m.fit', 'flat_m.fit'):
                if (folder/name).is_file():
                    (folder/name).rename(result/name)
            record['intermediate'] = {}
            for p in sorted(folder.glob('*pp_light_*.fit')):
                record['intermediate'][p.name] = sha(p)
                p.rename(result/p.name)
        write(result/'result.json', record)
        return record
