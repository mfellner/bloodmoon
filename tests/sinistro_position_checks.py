"""Plant independent guide stars, controls and target for 2024 ON identity tests."""
from astropy.io import fits
from astropy.time import Time, TimeDelta
from astropy.wcs import WCS
import numpy as np
from scipy.spatial import cKDTree

from apophis_positions import assess, self_test, to_pixel
from sinistro_positions import measure, metrics


def check():
    rng = np.random.default_rng(20240903)
    header = fits.Header({'NAXIS': 2, 'NAXIS1': 1024, 'NAXIS2': 1024,
                          'CRPIX1': 512., 'CRPIX2': 512., 'CTYPE1': 'RA---TAN',
                          'CTYPE2': 'DEC--TAN', 'CD1_1': .778/3600, 'CD1_2': 0.,
                          'CD2_1': 0., 'CD2_2': -.778/3600, 'CRVAL1': 268., 'CRVAL2': 7.,
                          'LONGITUD': 0., 'LATITUDE': 0., 'HEIGHT': 3000., 'TIMESYS': 'UTC',
                          'DATE-OBS': '2024-08-31T23:59:37.124', 'EXPTIME': 110.})
    epoch = Time([header['DATE-OBS']], scale='utc')+TimeDelta([55.], format='sec')
    header['MJD-OBS'] = Time(header['DATE-OBS'], scale='utc').mjd
    w = WCS(header)
    # Keep planted stars away from one another and the target.
    positions = rng.uniform(35, 980, (650, 2))
    clean = cKDTree(positions).query(positions, k=2)[0][:, 1] > 28
    target = np.array([510.3, 511.74])
    clean &= np.linalg.norm(positions-target, axis=1) > 40
    positions = positions[clean]
    catalog = np.zeros((len(positions), 11))
    catalog[:, :2] = w.all_pix2world(positions, 0)
    held = np.arange(len(positions)) < 24
    catalog[:, 10] = np.where(held, 14., 16.)
    predicted = np.zeros((1, 8))
    predicted[0, 1:3] = w.all_pix2world([target], 0)[0]
    predicted[0, 6:] = .035
    sky = (catalog, held, ~held, [0., 0., 3.], epoch, predicted, predicted)
    base = rng.normal(100., 1., size=(1024, 1024))
    shift = np.array([3.2, -6.4])
    noise = np.ones_like(base)
    mask = np.zeros_like(base, dtype=bool)

    def inject(z, point, amplitude):
        a, b = point+shift
        i, j = round(a), round(b)
        y, x = np.mgrid[j-10:j+11, i-10:i+11]
        z[y, x] += amplitude*np.exp(-((x-a)**2+(y-b)**2)/6.)

    for k, point in enumerate(positions):
        inject(base, point, 170. if held[k] else 60.)

    def trial(move, edge=0):
        z = base.copy()
        inject(z, target+move, 80.)
        section = np.s_[edge:1024-edge, :]
        record, plate = measure([1, 'source', '', 110.],
                                (header, z[section], noise[section], mask[section], 35000.), sky, 0, None)
        assert np.linalg.norm(to_pixel(plate, *predicted[0, 1:3])-target-shift+[0, edge]) < .15
        return record, assess(record)

    ok, problems = trial([0., 0.])
    assert not problems, problems
    assert ok['controls']['count'] == 24 and ok['controls']['loo_max'] < .05
    assert ok['target']['corrected_distance'] < .05
    trimmed, problems = trial([0., 0.], 1)
    assert not problems, problems
    assert trimmed['controls']['count'] == 24 and trimmed['controls']['loo_max'] < .05
    assert trimmed['target']['corrected_distance'] < .05
    np.testing.assert_allclose(trimmed['predicted'], np.array(ok['predicted'])-[0., 1.], atol=.05)
    wrong, problems = trial([2.5, 0.])
    assert problems == [[1, 'identity']]
    assert wrong['controls'] == ok['controls'] and wrong['guide'] == ok['guide']
    mask[505, 514] = True
    bad, problems = trial([0., 0.])
    assert problems == [[1, 'target mask']]
    complete = metrics(dict(local=[], geocenter=[], frames=[ok, wrong], failures=[[2, 'identity']]))
    assert complete['target_snr']['n'] == 2 and complete['failed_frames'] == 1
    assert complete['controls_loo_max']['maximum'] < .05
    report = dict(frames=[ok, dict(id=2, problem='field')], failures=[[2, 'field']])
    m = metrics(report)
    assert m['failed_frames'] == 1 and m['frames'] == 2 and m['plates'] == 1
    print('Synthetic clock rollover, 24 controls, independent target, false identity, mask and failed field OK')


if __name__ == '__main__':
    self_test()
    check()
