"""Cross-midnight signed primaries with planted motion and a break in cadence."""
import argparse
from datetime import datetime, timedelta
from pathlib import Path
import tempfile

import numpy as np
from astropy.io import fits

import didymos_trial as trial
from apophis_means import reference, ulps
from apophis_motion import subsets
from dslr import sha


def planted(folder):
    rng = np.random.default_rng(20220731)
    start = datetime.fromisoformat('2022-07-31T23:59:37.125')
    frames, files = [], []
    v, u = np.mgrid[:360, :420]
    for i in range(9):
        seconds = i*60+(i >= 4)*240
        x, y = 155.+seconds/60*1.5, 168.-seconds/60*.5
        peak = 550*np.exp(-((u-x)**2+(v-y)**2)/8.5)
        z = 150+peak+rng.normal(0, 3., u.shape)
        z[:8, :] = -15.
        header = fits.Header({'TIMESYS': 'UTC', 'FILTER': 'w', 'EXPTIME': 45.0,
                              'DATE-OBS': (start+timedelta(seconds=seconds)).isoformat(),
                              'OBSTYPE': 'EXPOSE'})
        p = folder/f'product-{146+i}.fits'
        fits.writeto(p, np.asarray(z, dtype='f4'), header, checksum=True)
        files.append(p)
        frames.append(dict(id=146+i, seconds=seconds, target=dict(x=x, y=y, sigma=.1)))
    return frames, files


def check(cli, siril, root):
    frames, files = planted(root)
    original = list(map(sha, files))
    msg = 'Light 2 · No unique target near the prediction. Check the position.'.encode()
    assert trial.refusal(msg, 9) == 2 and trial.refusal(msg, 1) is None
    assert trial.refusal(b'target missing', 9) is None
    assert trial.refusal(b'Light 3 cannot open target.fits', 9) is None
    for k in (146, 154):
        r = trial.reports(cli, files, frames, [[k, 'identity']], root/f'blocked-{k}')
        assert r['blocked'] == 'unverified endpoint' and not r['methods']
    bad = trial.reports(cli, files, frames, [[151, 'secondary']], root/'secondary')
    assert all(not m['passed'] for m in bad['methods'].values())
    for name, ids in subsets(len(files)).items():
        folder = root/name
        folder.mkdir()
        sources = [files[i] for i in ids]
        selected = [frames[i] for i in ids]
        reports = trial.reports(cli, sources, selected, [], folder/'reports')
        assert reports['marks'] == [[155, 168], [173, 162]]
        methods = reports['methods']
        assert not methods['ordinal_constant']['passed']
        assert methods['utc_constant']['passed'] and methods['utc_refined']['passed']
        for label, option in [('unaligned', None), ('tracked', methods['utc_refined']['option'])]:
            out = folder/label
            out.mkdir()
            for app in ('blood', 'siril'):
                result = trial.reduce(cli, siril, sources, out/app, app, option, warm=True)
                assert result['produced'] and result['option'] == option
                z = fits.getdata(out/app/'average.fit')
                if app == 'siril':
                    if option:
                        xy = np.asarray(result['psf'])
                        actual = np.array([[f['target'][k] for k in ('x','y')] for f in selected])
                        assert np.linalg.norm(xy-actual,axis=1).max() < .25
                else:
                    offsets = trial.offsets(folder/'reports', reports) if option else np.zeros((len(ids), 2))
                    expected, _ = reference(sources, offsets)
                    assert ulps(expected,z).max() <= 1 and z.min() < 0
                assert list(map(sha, files)) == original
    print('Blocked marks, failed interior, full and gap, two engines, UTC midnight and signed mean checked')


def interruption(cli, siril, root):
    import didymos_recovery as recovery
    root.mkdir()
    _, small = planted(root)
    files = []
    for path in small:
        data, h = fits.getdata(path, header=True)
        copy = root/('large-'+path.name)
        fits.writeto(copy, np.tile(data, (3, 3)), h, checksum=True)
        files.append(copy)
    for name, option in [('unaligned', None), ('tracked', '--track-utc=1.5,-0.5,155,168')]:
        case = root/name
        case.mkdir()
        for app in ('blood', 'siril'):
            folder = case/app
            row = trial.reduce(cli, siril, files, folder, app, option, warm=True)
            assert row['produced']
            dest = case/('retry-'+app)
            if app == 'blood':
                recovery.resume(cli, files, row, folder/'average.fit', dest)
            else:
                recovery.restart(cli, siril, files, row, dest)
            assert (dest/'recovery.json').is_file()


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli', type=Path)
    arg.add_argument('siril', type=Path)
    arg.add_argument('--interruption', action='store_true')
    a = arg.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        if a.interruption:
            interruption(a.cli.resolve(), a.siril.resolve(), Path(tmp)/'recovery')
        else:
            check(a.cli.resolve(), a.siril.resolve(), Path(tmp))
