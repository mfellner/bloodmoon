"""One signed LCOGT primary per input. No second calibration or scaling."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

from astropy.io import fits
import numpy as np

from apophis_bench import commands, measure, sequence
from apophis_motion import HEADER, assess, rate, truth
from apophis_positions import stats
from dslr import sha
from dslr_night import footprint, siril_cmd, timed
from flip_siril import write
import sinistro_trial
from sinistro_trial import check_stack, offsets, scratch, stage


def refusal(message, n):
    """Distinguish a specific target veto from any other failed reduction."""
    m = re.search(r'^Light (\d+) · No unique target near the prediction\.',
                  message.decode(errors='replace'), re.M)
    return int(m[1]) if m and 1 <= int(m[1]) <= n else None


def reports(cli, files, frames, failures, folder):
    """Use only the first and last eligible marks, even with missing interior reference fits."""
    folder.mkdir()
    assert len(files) == len(frames) >= 3
    ids = [r['id'] for r in frames]
    refused = [v for v in failures if v[0] in ids]
    marks = sinistro_trial.endpoints(frames, refused)
    out = dict(cli=sha(cli), ids=ids, inputs=list(map(sha,files)), reference_failures=refused, methods={})
    if marks is None:
        out['blocked'] = 'unverified endpoint'
    else:
        out['marks'] = marks.tolist()
        complete = all(isinstance(p.get('target'), dict) for p in frames)
        if complete:
            pos, _ = truth(frames)
            sig = np.array([r['target']['sigma'] for r in frames])
            out['reference_error'] = stats(np.hypot(sig[0], sig[1:-1]))
        times = np.array([r['seconds'] for r in frames])
        assert times[0] == 0 and np.all(np.diff(times) > 0)
        for utc, refine in ((False, False), (False, True), (True, False), (True, True)):
            name = ('utc' if utc else 'ordinal')+('_refined' if refine else '_constant')
            scale = times/60 if utc else np.arange(len(frames))
            velocity = rate(marks, scale[-1], utc)
            values = velocity+([str(x) for x in marks[0]] if refine else [])
            flag = ('--track-utc=' if utc else '--track=')+','.join(values)
            cmd = [cli, 'registration', flag, *files]
            job = subprocess.run(cmd, cwd=folder, capture_output=True, timeout=600)
            (folder/(name+'.log')).write_bytes(job.stderr)
            item = dict(option=flag, status=job.returncode, passed=False)
            out['methods'][name] = item
            if job.returncode:
                assert not job.stdout and job.returncode == 1
                failed = refusal(job.stderr, len(frames))
                item['target_error'] = failed is not None
                if failed is None:
                    item['failure'] = 'other CLI error'
                else:
                    item['failed_light'] = failed
            else:
                rows = job.stdout.decode('ascii').splitlines()
                assert len(rows) == len(files)+1 and rows[0] == HEADER
                (folder/('track-'+name+'.csv')).write_bytes(job.stdout)
                item['csv'] = hashlib.sha256(job.stdout).hexdigest()
                if complete:
                    unit = 'utc_minute' if utc else 'light'
                    item.update(assess(job.stdout, pos, scale, unit, marks, velocity, refine))
                    item['passed'] = item['passed'] and not refused
            print(name, item['status'], item.get('failed_light', ''), item['passed'], flush=True)
    assert out['inputs'] == list(map(sha,files))
    write(folder/'motion.json', out)
    return out


def siril_start(siril, folder, files, option):
    lines = ['requires 1.4.0', 'setcpu 1', 'set32bits']
    if option:
        lines.extend(commands(files, option)[0])
    else:
        lines.extend(['stack light_ mean none -nonorm -out=average', 'load average.fit'])
    return siril_cmd(siril, folder, lines)


def siril_apply(siril, folder, xy):
    seq = folder/'light_.seq'
    with seq.open('x') as out:
        out.write(sequence(xy-xy[0]).replace("S 'move_'", "S 'light_'"))
    recipe = ['requires 1.4.0', 'setcpu 1', 'set32bits',
              'seqapplyreg light_ -interp=linear -framing=current',
              'stack r_light_ mean none -nonorm -out=average', 'load average.fit']
    script = folder/'integrate.ssf'
    with script.open('x') as out:
        out.write('\n'.join(recipe)+'\n')
    return [siril, '-d', folder, '-i', folder/'settings.cfg', '-s', script]

def siril_track(siril, folder, dest, files, steps, result):
    log = (dest/'run.log').read_text(errors='replace')
    assert 'Script execution finished successfully' in log
    xy, missing = measure(log, fits.getheader(files[0])['NAXIS2'], len(files))
    if xy is None:
        result.update(missing=missing or list(range(1, len(files)+1)), failure='psf')
        return
    assert np.isfinite(xy).all() and xy.shape == (len(files), 2)
    result['psf'] = xy.tolist()
    cmd = siril_apply(siril, folder, xy)
    steps.append(timed(dest/'integrate.log', folder, cmd))


def reduce(cli, siril, sources, result, engine, option, warm=False, provenance=None):
    """Measure only the reduction, including startup, assistance and reopen."""
    assert engine in ('blood', 'siril')
    result.mkdir()
    record = dict(produced=False, option=option, assisted=bool(engine == 'siril' and option))
    if provenance is not None:
        record['provenance'] = provenance
    with scratch(result, record) as folder:
        files = stage(folder, {'L': sources})['L']
        before = list(map(sha, files))
        initial = footprint(folder)
        master = folder/'average.fit'
        h = fits.getheader(files[0])
        steps = []
        record.update(steps=steps, initial=initial)
        start = time.perf_counter()
        try:
            if engine == 'blood':
                flags = [option] if option else []
                cmd = [cli, 'stack', 'mean', master, *flags, *files]
                steps.append(timed(result/'run.log', folder, cmd))
                steps.append(timed(result/'reopen.log', folder, [cli, 'info', master]))
            else:
                cmd = siril_start(siril, folder, files, option)
                steps.append(timed(result/'run.log', folder, cmd))
                if option:
                    siril_track(siril, folder, result, files, steps, record)
        except subprocess.CalledProcessError as e:
            record['failure'] = 'process'
            last = 'run' if not steps else 'reopen' if engine == 'blood' else 'integrate'
            item = json.loads((result/(last+'.json')).read_bytes())
            assert item['exit'] == e.returncode
            steps.append(item)
            if engine == 'blood':
                message = (result/(last+'.log')).read_bytes()
                record['failed_light'] = refusal(message, len(files))
        record['startup_to_reopen'] = time.perf_counter()-start
        record['rss'] = max((s['peak_rss'] or 0) for s in steps)
        record['launches'] = len(steps)
        after = footprint(folder)
        record['storage'] = {k: after[k]-initial[k] for k in initial}
        assert list(map(sha, files)) == before == list(map(sha, sources))
        if 'failure' not in record:
            if engine == 'siril':
                last = 'integrate' if option else 'run'
                log = (result/(last+'.log')).read_text(errors='replace')
                check_stack(log, len(files))
                record['normalizations'] = log.count('Normalizing input data to our float range')
                if option:
                    assert len(list(folder.glob('r_light_*.fit'))) == len(files)
            image, header = fits.getdata(master, header=True)
            assert header['BITPIX'] == -32 and image.shape == (h['NAXIS2'], h['NAXIS1'])
            assert np.isfinite(image).all()
            record.update(produced=True, sha256=sha(master), negative=int((image < 0.).sum()),
                          pixels=hashlib.sha256(image.astype('<f4').tobytes()).hexdigest(),
                          size=master.stat().st_size, order=header.get('ROWORDER'),
                          celestial_wcs='CTYPE1' in header or 'CTYPE2' in header)
        else:
            record['published_despite_failure'] = master.exists()
        if warm:
            for name in ('recipe.ssf', 'integrate.ssf', 'average.fit', 'light_.seq', 'r_light_.seq'):
                if (folder/name).is_file():
                    (folder/name).rename(result/name)
        write(result/'result.json', record)
        return record
