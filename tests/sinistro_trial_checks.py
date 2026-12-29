"""Calibrated motion trial using disposable files with known noise and offsets."""
import argparse
from datetime import datetime, timedelta
from pathlib import Path
import tempfile

import numpy as np
from astropy.io import fits

import apophis_quality
from apophis_means import reference, ulps
from flip_siril import write
from apophis_motion import subsets
from sinistro_cli import planted as raw_frame
from sinistro_workflow import assemble, outcome, reopen
from dslr_night import paths
import paired_recovery as recovery
from sinistro_recovery import siril_retry
from sinistro_quality import reference_images, siril_sampling
import sinistro_trial as trial


def planted(folder):
    rng = np.random.default_rng(20240904)
    v, u = np.mgrid[:160, :160]
    detector = 1000+v % 2*10+u % 2
    gain = np.ones_like(u, dtype=float)
    gain[:, :40] = .5
    gain[:, -40:] = 1.5
    start = datetime.fromisoformat('2024-08-31T23:59:37.125')
    frames = []
    group = dict(L=[], B=[], F=[])
    calibrated = []
    for k, count in zip(group, (9, 3, 4), strict=True):
        for i in range(count):
            p = folder/f'{trial.NAMES[k]}_{i+1:05}.fit'
            if k == 'L':
                seconds = i*60+(i >= 4)*240
                x, y = 55.+seconds/60*1.5, 68.-seconds/60*.5
                peak = 550*np.exp(-((u-x)**2+(v-y)**2)/8.5)
                z = 150+peak+rng.normal(0, 3., u.shape)
                z[:8, :] = -15.
                data = (detector+z*gain).astype('f4')
                frames.append(dict(id=100+i, seconds=seconds, target=dict(x=x, y=y, sigma=.1)))
                calibrated.append((data-detector).astype('f4')/gain.astype('f4'))
            else:
                seconds = -60*(i+1)
                data = detector+(i-1 if k == 'B' else (3000+2000*i)*gain)
            header = fits.Header({'TIMESYS': 'UTC', 'FILTER': 'w', 'EXPTIME': dict(B=0, F=2, L=45)[k],
                                  'DATE-OBS': (start+timedelta(seconds=seconds)).isoformat(),
                                  'OBSTYPE': dict(B='BIAS', F='SKYFLAT', L='EXPOSE')[k]})
            fits.writeto(p, np.asarray(data, dtype='f4'), header)
            group[k].append(p)
    truth = []
    for i, z in enumerate(calibrated):
        p = folder/f'known_{i:05}.fit'
        fits.writeto(p, z)
        truth.append(p)
    return frames, group, truth


def interruption(cli, siril, root):
    """Provide enough tiles for an actual interrupted checkpoint."""
    root.mkdir()
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        folder = Path(tmp)
        _, group, _ = planted(folder)
        for key in group:
            for p in group[key]:
                data, header = fits.getdata(p, header=True)
                fits.writeto(p.with_name('large-'+p.name), np.tile(data, (4, 4)), header)
            group[key] = [p.with_name('large-'+p.name) for p in group[key]]
        for name, flag in [('plain', None), ('tracked', '--track-utc=1.5,-0.5,55,68')]:
            warm = root/name
            warm.mkdir()
            for engine in ('blood', 'siril'):
                out = warm/engine
                run = trial.reduce(cli, siril, group, out, engine, flag, warm=True)
                assert run['produced']
                if engine == 'blood':
                    recovery.blood(cli, paths(group), trial.roles(group), out/'average.fit',
                                   warm/'recover-blood', masters=[trial.MASTERS], align=flag)
                else:
                    siril_retry(cli, siril, group, run, warm/'recover-siril')
    print('Interrupted unaligned and tracked reductions, stale sources, retry and reopen OK')


def check(cli, siril, root):
    root.mkdir()
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        base = Path(tmp)
        original = {k: [] for k in ('L', 'B', 'F')}
        for k in original:
            file = base/(k+'.fits.fz')
            raw_frame(file)
            original[k].append(file)
        assembled, record = assemble(cli, original, base/'test')
        assert len(assembled) == len(record['outputs']) == 3 and len(set(record['outputs'])) == 1
        assert reopen(cli, original, base/'test') == assembled
        changed = assembled['B'][0]
        changed.chmod(0o600)
        with changed.open('r+b') as out:
            out.write(b'A')
        try:
            reopen(cli, original, base/'test')
        except AssertionError:
            print('Changed detector rejected')
        else:
            raise AssertionError('unsafe reuse')
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        frames, group, truth = planted(Path(tmp))
        # A driver failure keeps the evidence outside the temporary stage.
        try:
            with trial.scratch(root, dict(produced=False)) as staging:
                (staging/'evidence.fit').write_bytes(b'test')
                (staging/'light_00001.fit').write_bytes(b'copy')
                raise ValueError('planted abort')
        except ValueError:
            pass
        assert not staging.exists() and (root/'aborted.json').is_file()
        assert [p.name for p in (root/'aborted').iterdir()] == ['evidence.fit']
        # A failed endpoint must not fall through to a different manual mark.
        invalid = trial.reports(cli, group, frames, [[100, 'identity']], root/'blocked')
        assert invalid['blocked'] == 'unverified endpoint' and not invalid['methods']
        assert trial.endpoints(frames, [[108, 'identity']]) is None
        fractional = frames[:-1]+[dict(id=108, target=dict(x=71.5, y=62.5))]
        assert trial.endpoints(fractional, []).tolist() == [[55, 68], [72, 62]]
        assert trial.endpoints(frames, [[104, 'identity']]).tolist() == [[55, 68], [73, 62]]
        # Do not publish timings as an advantage for unsuccessful trials.
        good = dict(produced=True, pixels='abcdef', startup_to_reopen=1., rss=2,
                    storage=dict(logical=3, allocated=4))
        failed = dict(produced=False)
        assert outcome([good]*6)['startup_to_reopen'] == [1., 1., 1.]
        assert 'rss' not in outcome([good]*5+[failed])
        assert 'rss' not in outcome([failed]+[good]*5)
        assert 'rss' not in outcome([good]*5+[dict(good, pixels='other')])
        for case, ids in subsets(len(frames)).items():
            record = [frames[i] for i in ids]
            inputs = dict(group, L=[group['L'][i] for i in ids])
            expected = [truth[i] for i in ids]
            out = root/case
            out.mkdir()
            ref = out/'reference'
            ref.mkdir()
            computed, scales = reference_images(inputs, ref)
            for x, y in zip(expected, computed, strict=True):
                np.testing.assert_array_equal(fits.getdata(x), fits.getdata(y))
            attempts = trial.reports(cli, inputs, record, [], out/'reports')
            motion = attempts['methods']['utc_refined']
            assert motion['passed'] and motion['displacement']['rms'] < .05
            assert not attempts['methods']['ordinal_constant']['passed']
            option = motion['option']
            assert option == '--track-utc=1.5,-0.5,55,68'
            shifts = trial.offsets(out/'reports', attempts)
            for name in ('blood', 'siril'):
                for label, method in [('unaligned', None), ('tracked', option)]:
                    result = out/(name+'-'+label)
                    record = trial.reduce(cli, siril, inputs, result, name, method, warm=True)
                    assert record['produced'], record
                    received = fits.getdata(result/'average.fit')
                    assert received.shape == (160, 160)
                    if name == 'blood':
                        truth_image, _ = reference(expected, shifts if method else np.zeros_like(shifts))
                        error = int(ulps(truth_image, received).max())
                        print(name, case, label, 'max ULP', error)
                        assert error <= 1 and (received < 0.).sum() == 1280
                        if method:
                            assert not record['celestial_wcs']
                    else:
                        factor = 65535.*scales['whole']/scales['center']
                        sampling = siril_sampling(result, expected, factor, received, bool(method))
                        assumed = np.zeros_like(shifts)
                        if method:
                            xy = np.array(record['psf'])
                            assumed = xy-xy[0]
                        signed = apophis_quality.signed_mean(expected, assumed, received, scale=factor)
                        assert signed['expected_negative'] == 1280
                        write(result/'signed.json', dict(sampling=sampling, signed=signed))
                        print(name, case, label, 'lost negatives', signed['lost_negative'])
                        print(name, case, label, 'corrected ratio', sampling['corrected'][0]['median_ratio'],
                              'lost negative', sampling['corrected'][0]['missing_negative'], 'own mean ULP',
                              sampling['own_mean']['max_ulp'])
                    if name == 'siril' and method:
                        xy = np.array(record['psf'])
                        pos = np.array([[frames[i]['target'][k] for k in ('x', 'y')] for i in ids])
                        scores = apophis_quality.position_errors(xy, pos)
                        print(name, case, label, 'RMS', scores['displacement']['rms'])
                        assert scores['passed']
    print('Moving calibration, signed data, time gap, both endpoint marks, PSFs and reopen OK')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for k in ('cli', 'siril', 'dest'):
        arg.add_argument(k, type=Path)
    arg.add_argument('--recovery', action='store_true')
    a = arg.parse_args()
    (interruption if a.recovery else check)(a.cli.resolve(), a.siril.resolve(), a.dest.resolve())
