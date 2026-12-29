"""Check the signed 2024 ON detector reference and its rejection paths."""
import numpy as np
from sinistro_reference import Calibration, gain_map, require_receipt


def reject(fn, *args):
    try:
        fn(*args)
    except (ValueError, AssertionError):
        return
    raise AssertionError('unexpected acceptance')


def edge_cases():
    from sinistro_reference import edge_rows
    valid = np.ones((1024, 1024))
    assert edge_rows(valid, True) == edge_rows(valid, False) == 0
    border = valid.copy()
    border[[0, -1]] = -1
    reject(edge_rows, border, False)
    assert edge_rows(border, True) == 1
    partial = border.copy()
    partial[0, 0] = 3
    interior = border.copy()
    interior[10, 4] = 0
    invalid = border.copy()
    invalid[0, 42] = np.nan
    for a in [partial, np.roll(border, 1, 0), interior, invalid, border.T, border[:, 1:]]:
        reject(edge_rows, a, True)


def check():
    edge_cases()
    gains = gain_map([1, 2, 3, 4], 2)
    np.testing.assert_array_equal(gains, [[2, 2, 3, 3], [2, 2, 3, 3], [1, 1, 4, 4], [1, 1, 4, 4]])
    reject(gain_map, [1, 0, 4, 3], 2)
    bias = np.array([np.full_like(gains, b) for b in (18, 19, 20, 21, 100)])
    response = np.array([[.5, 1, 1, 1.5]]*4)
    flat = np.array([20+response*s for s in (40, 100, 140, 400)])
    setup = Calibration(bias, flat)
    assert setup.mean == 120
    light = np.array([[10, 20, 70, 200]]*4)
    z, sigma, mask = setup.light(light, gains, read=2., limit=300)
    assert z.dtype == np.float32
    assert np.isfinite(sigma).all() and (sigma > 0).all() and not mask.any()
    np.testing.assert_array_equal(z, [[-20, 0, 50, 120]]*4)
    # z=0 means zero flat contribution and no covariance cancellation.
    # The read floor dominates 1 ADU MAD only in the lowest-gain quadrant.
    read_var = (2/gains[:, 1])**2
    reference = np.maximum(1.4826**2, read_var)*np.pi/10
    np.testing.assert_allclose(sigma[:, 1]**2, read_var+reference)
    # z=normalization cancels the shared bias term entirely.
    expected = (180/gains[:, 3]+(2/gains[:, 3])**2)*1.5/1.5**2
    np.testing.assert_allclose(sigma[:, 3]**2, expected)
    _, _, mask = setup.light(light, gains, read=2., limit=200)
    assert mask.sum() == 4 and mask[:, 3].all()
    _, _, mask = setup.light(light*0, gains, read=2., limit=200)
    assert mask.sum() == 4 and mask[:, 3].all()
    reject(Calibration, bias, 0*flat+20)
    reject(Calibration, bias, flat[:, :-1])
    reject(Calibration, bias, np.full_like(flat, np.nan))
    reject(setup.light, light[:, :-1], gains, 2., 300)
    reject(setup.light, light, gains, -1., 300)
    # For well-separated twilight levels, the median's active ranks are
    # fixed. Check both cases with independently redrawn shot/read noise.
    rng = np.random.default_rng(20240903)
    b = rng.normal(1000., 2., (17, 100, 200))
    floor = np.median(b, axis=0).var()
    assert abs(floor/(4*np.pi/34)-1) < .06
    for n in (5, 10):
        levels = np.linspace(3000, 9000, n)[:, None, None]
        sim = 1000+rng.poisson(levels*4, (n, 100, 200))/4+rng.normal(0., 2., (n, 100, 200))
        trial = Calibration(b, sim)
        empirical = np.median(sim, axis=0).var()
        expectation = trial.flat_factor*(6000/4+4.)
        print(n, 'twilight levels, measured / predicted variance', round(empirical/expectation, 4))
        assert abs(empirical/expectation-1) < .04
    record = dict(id=19, size=6, sha256='d'*64, gains=[1, 2, 3, 4], raw_planes=['e'*64]*4)
    report = dict(split='development', records=[record], failures=[])
    rows = [[19, 'control']]
    require_receipt(report, 'development', rows)
    reject(require_receipt, report, 'validation', rows)
    reject(require_receipt, report, 'development', rows*2)
    reject(require_receipt, report, 'development', [[15, 'other']])
    reject(require_receipt, dict(report, failures=['bad raw plane']), 'development', rows)
    print('Quadrant layout, signed samples, median, covariance, mask and receipt controls OK')


if __name__ == '__main__':
    check()
