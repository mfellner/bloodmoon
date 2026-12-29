"""Camera-band flux, sky and profile tests for the reserved DSLR night.

Reference apertures integrate actual CFA samples before demosaic. Model
parameters come from detector-only positions, never the applications.
Reported magnitudes are instrumental differences on this camera.
"""
import numpy as np
from astropy.io import fits
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

from dslr_registration import master
from dslr_positions import detect
from flip_siril import write
from flip_quality import scatter, ratios

Y, X = np.mgrid[-18:19, -18:19]
CFA = np.array([[1, 2], [0, 1]])  # GBRG in the active rectangle
BANDS = ('R', 'G', 'B')


def pose(matches):
    # Independent least squares on measured green sites. Both arrays
    # are in displayed top-down detector coordinates with zero origin.
    assert len(matches) >= 3, 'Insufficient independent anchors for a photometric aperture'
    z = matches @ np.array([1., 1j, 0., 0.])
    w = matches @ np.array([0., 0., 1., 1j])
    a, b = np.linalg.lstsq(np.column_stack((z, np.ones_like(z))), w, rcond=None)[0]
    assert .95 < abs(a) < 1.05
    return a, b


def transform(points, model):
    a, b = model
    v = (points @ np.array([1., 1j]))*a + b
    return np.column_stack((v.real, v.imag))


def inside(points):
    return ((points >= 24) & (points < [5616-24, 3744-24])).all(axis=1)


def flux(image, point, raw=False):
    x, y = np.rint(point).astype(int)
    patch = image[..., y-18:y+19, x-18:x+19].astype('f8')
    dx, dy = X + x-point[0], Y + y-point[1]
    r = np.hypot(dx, dy)
    # A one-pixel linear transition gives each boundary pixel a
    # fractional weight. Apply the same aperture rule to all three images.
    weight = np.clip(8.5-r, 0, 1)
    sky = (r >= 12) & (r <= 17)
    if raw:
        phase = CFA[(Y+y) % 2, (X+x) % 2]
        return np.array([area*np.sum(weight*(phase == k)*(patch-np.median(patch[sky & (phase == k)])))
                         for k, area in enumerate((4, 2, 4))])
    return np.sum(weight*(patch-np.median(patch[:, sky], axis=1)[:, None, None]), axis=(1, 2))


def fwhm(green, p):
    x, y = np.rint(p).astype(int)
    patch = green[y-18:y+19, x-18:x+19].astype('f8')
    inner = X**2 + Y**2 <= 6**2
    sky = patch[(X**2 + Y**2 >= 12**2) & (X**2 + Y**2 <= 17**2)]
    peak = np.max(patch[inner]) - np.median(sky)
    if peak <= 0:
        return np.nan
    samples = (patch[inner]-np.median(sky))/peak

    def residual(a):
        base, amp, dx, dy, sigma = a
        r = (X[inner]-dx)**2 + (Y[inner]-dy)**2
        return base + amp*np.exp(-.5*r/sigma**2) - samples

    fit = least_squares(residual, [0., 1., p[0]-x, p[1]-y, 1.6], loss='soft_l1',
                        f_scale=max(.02, 2*scatter(sky)/peak), max_nfev=80,
                        bounds=([-1., 0., -3., -3., .3], [1., 10., 3., 3., 6.]))
    return fit.x[4]*np.sqrt(8*np.log(2)) if fit.success and not fit.active_mask.any() else np.nan


def load(path):
    frame, h = fits.getdata(path, header=True)
    order = h['ROWORDER']
    assert order in ('TOP-DOWN', 'BOTTOM-UP') and frame.shape == (3, 3744, 5616)
    return frame[:, ::-1] if order == 'BOTTOM-UP' else frame


def independent(groups, study):
    held = np.loadtxt(study/'held.csv', delimiter=',', skiprows=1, ndmin=2)
    rows = np.loadtxt(study/'positions.csv', delimiter=',', skiprows=1, ndmin=2)
    models = [(1., 0.)] + [pose(rows[rows[:, 0] == k, 1:5]) for k in range(2, len(groups['light'])+1)]
    dark = master(groups['dark'])
    flat = master(groups['flat']) - master(groups['bias'])
    assert flat.min() > 0
    sy, sx = np.array(flat.shape)//3
    scale = flat.mean(dtype='f8')
    center = flat[sy:2*sy, sx:2*sx].mean(dtype='f8')
    divisor = (flat.astype('f8')/scale).astype('f4')
    valid = np.ones(len(held), bool)
    totals = np.zeros((len(held), 3))
    for j, (path, model) in enumerate(zip(groups['light'], models, strict=True)):
        raw = fits.getdata(path)
        light = (raw.astype('f4')-dark)/divisor
        if not j:
            _, peaks, _, _ = detect(light)
            y, x = np.mgrid[110:3650:64, 110:5510:64]
            grid = np.column_stack((x.ravel(), y.ravel()))
            blanks = grid[cKDTree(peaks).query(grid)[0] > 22]
            bg = []
        centers = transform(held, model)
        valid &= inside(centers)
        for i in np.flatnonzero(valid):
            x, y = np.rint(centers[i]).astype(int)
            if raw[y-6:y+7, x-6:x+7].max() >= 14040:
                valid[i] = False
            else:
                totals[i] += flux(light, centers[i], raw=True)
        blanks = blanks[inside(transform(blanks, model))]
        bg.append(float(np.median(light[::16, ::16])))
    totals /= len(models)
    valid &= (totals > 0).all(axis=1)
    assert valid.sum() >= 12 and len(blanks) >= 50, (valid.sum(), len(blanks))
    return held[valid], totals[valid], blanks, dict(whole=float(scale), center=float(center),
        initial=len(held), used=int(valid.sum()), sky_median_range=[min(bg), max(bg)])


def metrics(values):
    return dict(n=len(values), rms=float(np.sqrt(np.mean(values**2))),
                bias=float(np.mean(values)), median=float(np.median(values)),
                p95_abs=float(np.percentile(abs(values), 95)), worst_abs=float(np.max(abs(values))))


def evaluate(frame, points, blank, truth):
    stars = np.array([flux(frame, p) for p in points])
    sky = np.array([flux(frame, p) for p in blank])
    green = frame[1]
    sky_levels = np.array([np.median(green[y-16:y+16, x-16:x+16]) for x, y in blank])
    widths = np.array([fwhm(green, p) for p in points])
    assert np.isfinite(widths).all() and (stars > 0).all(), 'Retain the complete common star sample'
    delta = -2.5*np.log10(stars/truth)
    result = dict(stars=len(points), blank_count=len(sky), sky_level=float(np.median(sky_levels)),
                  sky_scatter=float(scatter(sky_levels)), width=float(np.median(widths)),
                  green_snr=float(np.median(stars[:, 1])/scatter(sky[:, 1])),
                  magnitude={name: metrics(delta[:, k]) for k, name in enumerate(BANDS)},
                  flux_bias={name: float(np.mean(stars[:, k]/truth[:, k]-1))
                             for k, name in enumerate(BANDS)},
                  red_green=metrics(delta[:, 0]-delta[:, 1]), blue_green=metrics(delta[:, 2]-delta[:, 1]))
    return result, stars, widths, sky[:, 1]


def measure(groups, study, warm, root):
    points, truth, blank, scales = independent(groups, study)
    report = dict(reference=scales)
    distributions, sky = [], []
    for name in ('blood', 'siril'):
        frame = load(warm/name/'average.fit')
        # Siril 1.4.6 normalizes the master flat by its central third.
        # Convert normalized units back to ADU on the common whole-field
        # scale. No fitted color, scale or zero point from output stars.
        scale = 1. if name == 'blood' else 65535.*scales['whole']/scales['center']
        if name == 'siril':
            # Verify that this product actually uses normalized float samples.
            assert 0 < np.median(frame[1, ::10, ::10]) < 1 and np.max(frame) < 2
        result, stars, width, noise = evaluate(frame.astype('f8')*scale, points, blank, truth)
        result['scale'] = scale
        report[name] = result
        distributions.append(np.column_stack((stars[:, 1], width)))
        sky.append(noise)
        np.savetxt(root/(name+'-apertures.csv'), np.column_stack((points, truth, stars, width)),
                   delimiter=',', header='x,y,raw_r,raw_g,raw_b,r,g,b,green_fwhm', comments='')
        print(name, result, flush=True)
    report['paired_95'] = ratios(*distributions, *sky)
    write(root/'quality.json', report)
    assert max(r['rms'] for r in report['blood']['magnitude'].values()) <= .05
    assert max(report['blood'][k]['rms'] for k in ('red_green', 'blue_green')) <= .05


def control():
    points = np.array([[30., 32.], [84., 23.], [53., 66.], [98., 71.]])
    other = [131., 101.] - points
    np.testing.assert_allclose(transform(points, pose(np.column_stack((points, other)))), other)
    a = np.mgrid[:96, :136]
    mosaic = CFA[a[0] % 2, a[1] % 2]
    frame = np.array([np.full_like(a[0], 300., dtype='f8') for _ in range(3)])
    src = 900*np.exp(-.5*((a[0]-40.1)**2 + (a[1]-59.2)**2)/1.7**2)
    for k, gain in enumerate((.6, 1., 1.4)):
        frame[k] += gain*src
    raw = np.choose(mosaic, frame)
    p = [59.2, 40.1]
    np.testing.assert_allclose(flux(raw, p, True), flux(frame, p), rtol=.0001)
    np.testing.assert_allclose(fwhm(frame[1], p), 1.7*np.sqrt(8*np.log(2)), rtol=.00001)
    assert np.all(flux(frame[::-1], p)[[0, 2]] != flux(frame, p)[[0, 2]])
    for offset in ((0, 0), (1, 1)):
        damaged = raw.copy()
        damaged[offset[0]::2, offset[1]::2] = 300.
        assert .49 < flux(damaged, p, True)[1]/flux(raw, p, True)[1] < .51
    np.testing.assert_allclose(flux(raw-310., p, True), flux(raw, p, True), rtol=1.e-12)
    print('Independent flip, signed mosaic aperture, RGB order and width checks passed')


if __name__ == '__main__':
    control()
