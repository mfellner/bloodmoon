"""Independent positions from measured green sites in private DSLR test frames.

The two registration programs receive identical test images. Source detection,
centroiding and associations do not use either program's transform or guides.
Keep all derived images and source coordinates in the user's private lab.
"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from astropy.io import fits
from scipy import ndimage
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

import dslr_registration as detector
from dslr import sha
import flip
import flip_siril
import m17

SCRIPT = """requires 1.4.0
setcpu 1
set32bits
load light_00001.fit
setref light 1
register light -transf=similarity -interp=linear
"""

Y, X = np.mgrid[-9:10, -9:10]


def measure(image, raw, xy, counts=None):
    """Fit the detector sites without interpolation, in storage order."""
    def reject(reason):
        if counts is not None:
            counts[reason] = counts.get(reason, 0) + 1
        return None

    x, y = np.floor(xy).astype(int)
    if min(x, y, image.shape[1]-1-x, image.shape[0]-1-y) < 20:
        return reject('edge')
    data = image[y-9:y+10, x-9:x+10]
    core = (X-.5)**2 + (Y-.5)**2 < 5**2
    # The active area plateaus below LibRaw's nominal 15600 ADU.
    # Require headroom in all colors, including pixels near the core.
    if np.max(raw[y-6:y+7, x-6:x+7]) >= 14040:
        return reject('headroom')
    green = (X + x + Y + y) % 2 == 0
    u, v, samples = X[green], Y[green], data[green].astype('f8')
    sky = samples[(u-.5)**2 + (v-.5)**2 > 8**2]
    base = np.median(sky)
    noise = max(1., 1.4826 * np.median(np.abs(sky-base)))
    height = np.percentile(data[green & core], 90) - base
    if height < 8 * noise:
        return reject('contrast')

    def residual(p):
        floor, ax, ay, peak, dx, dy, sx, sy, skew = p
        r = (u-dx) / sx
        t = (v-dy) / sy
        return floor + ax*u + ay*v + peak*np.exp(-.5*(r*r + t*t + 2*skew*r*t)) - samples

    # Scale the fit in detector units. A one-pixel error moves the core by
    # thousands of ADU. Equal numerical steps across these parameters can
    # leave a perfectly isolated core unconverged within 40 evaluations.
    weight = np.maximum(0., samples - base - 4*noise)
    weight[(u-.5)**2 + (v-.5)**2 > 4**2] = 0.
    if weight.sum() <= 0:
        return reject('empty')
    dx, dy = np.average([u, v], axis=1, weights=weight)
    start = [base, 0., 0., weight.max(), np.clip(dx, -2., 3.),
             np.clip(dy, -2., 3.), 1.2, 1.2, 0.]
    scale = [noise, noise/8, noise/8, height, 1., 1., 1., 1., .2]
    bound = [np.inf, np.inf, np.inf, np.inf, 4., 4., 7., 7., .85]
    result = least_squares(residual, start, loss='soft_l1', f_scale=2*noise,
                           bounds=([-np.inf]*3 + [0., -3., -3., .5, .5, -.85], bound),
                           x_scale=scale, max_nfev=40, xtol=1.e-7, ftol=1.e-7)
    _, _, _, peak, dx, dy, sx, sy, skew = result.x
    if (not result.success or peak < 12*noise or max(abs(dx-.5), abs(dy-.5)) > 2.5
            or min(sx, sy) < .8 or max(sx, sy) > 5 or abs(skew) > .65
            or np.median(abs(result.fun)) > .10 * peak):
        return reject('profile' if result.success else 'unconverged')
    # A robust fit can follow just one core and downweight the other.
    # Veto large positive residuals on the original sensor sites. The
    # test uses no displacement or fitted positions from either program.
    nearby = (u-dx)**2 + (v-dy)**2 <= 7**2
    if np.max(-result.fun[nearby]) > max(.25*peak, 8*noise):
        return reject('secondary')
    return np.array([x+dx, y+dy])


def detect(image):
    small = (image[::2, ::2] + image[1::2, 1::2]) * .5
    band = ndimage.gaussian_filter(small, .9) - ndimage.gaussian_filter(small, 4.)
    noise = 1.4826 * np.median(abs(band - np.median(band)))
    peaks = (band == ndimage.maximum_filter(band, 7)) & (band > 8*noise)
    y, x = np.where(peaks)
    coords = np.column_stack((x, y))*2 + .5
    return flip.highpass(small), coords, band[y, x], noise


def reference(image, raw):
    fixed, xy, band, noise = detect(image)
    distances = cKDTree(xy).query(xy, k=2)[0][:, 1]
    good = (distances >= 24) & (band > 18*noise) & (band < 2400)
    cells = np.floor(xy * [6, 4] / image.shape[::-1]).astype(int)
    counts = np.zeros((4, 6), int)
    held, rejected = [], {}
    for i in np.argsort(-band, kind='stable'):
        u, v = cells[i]
        if not good[i] or counts[v, u] >= 8:
            continue
        center = measure(image, raw, xy[i], rejected)
        if center is not None:
            held.append(center)
            counts[v, u] += 1
    assert len(held) >= 8, counts
    return fixed, np.array(held), counts, rejected


def pairs(image, raw, fixed, held):
    moving, targets, _, _ = detect(image)
    direct, shift = flip.match(moving, fixed)
    reverse, inverted = flip.match(moving[::-1, ::-1], fixed)
    turned = reverse > direct
    # flip.match reports offsets on the two-pixel superpixel grid.
    guesses = (np.array(image.shape[::-1]) - 1 - held - 2*inverted
               if turned else held + 2*shift)
    result, rejected = [], {}
    if max(direct, reverse) >= .25 and abs(direct-reverse) >= .15:
        d, which = cKDTree(targets).query(guesses, k=2)
        used = set()
        for p, dist, row in zip(held, d, which, strict=True):
            if dist[0] > 8 or dist[1] < 16:
                rejected['association'] = rejected.get('association', 0) + 1
                continue
            center = measure(image, raw, targets[row[0]], rejected)
            if center is None:
                continue
            assert row[0] not in used
            used.add(row[0])
            result.append([*p, *center])
    else:
        rejected['orientation'] = len(held)
    assert sum(rejected.values()) + len(result) == len(held)
    return np.array(result).reshape(-1, 4), dict(direct=direct, reverse=reverse, turned=turned,
                                                  rejected=rejected)


def mask(image, points):
    # Determine every sky level before changing the copy. A fixed detector
    # order also makes the fill invariant to ordering of nearby positions.
    updates = []
    for x, y in sorted(map(tuple, np.rint(points).astype(int))):
        block = image[y-16:y+17, x-16:x+17]
        assert block.shape == (33, 33)
        updates.append((block, np.median(block)))
    for block, sky in updates:
        block[:] = sky


def write_frame(path, image):
    assert np.isfinite(image).all()
    fits.writeto(path, image.astype('f4', copy=False), fits.Header({'ROWORDER': 'TOP-DOWN'}))
    path.chmod(0o400)


def starlist(root, index, height):
    xy = np.loadtxt(root/f'cache/light_{index:05}.lst', usecols=(5, 6), ndmin=2)
    xy[:, 0] -= .5
    xy[:, 1] = height - .5 - xy[:, 1]
    return xy


def register(cli, files, report):
    with report.open('xb') as f:
        subprocess.run([cli, 'registration', 'similarity', *files], cwd=report.parent,
                       stdout=f, check=True, timeout=600)


def compare(cli, siril, root, files, height):
    before = [sha(p) for p in files]
    report = root/'masked.csv'
    register(cli, files, report)
    (root/'trial.ssf').write_text(SCRIPT)
    (root/'trial.cfg').touch(exist_ok=False)
    m17.run(root, 'siril', [siril, '-d', root, '-i', root/'trial.cfg', '-s', root/'trial.ssf'])
    assert before == [sha(p) for p in files]
    return flip_siril.models(report, root/'light_.seq', height)


def apply(model, xy):
    return xy @ model[:2, :2].T + model[:2, 2]


def control(cli, siril, root):
    root.mkdir()
    rng = np.random.default_rng(132847)
    points = np.column_stack((rng.uniform(48, 1200, 130), rng.uniform(43, 730, 130)))
    peak = rng.uniform(.08, .62, len(points))
    corners = np.array([[0, 0], [1247, 0], [0, 783], [1247, 783]])
    files, truths = [], []
    for k, (sign, dx, dy) in enumerate([(1, 0., 0.), (1, 3.125, -7.375),
                                        (-1, 1250.125, 775.625)], 1):
        a = rng.normal(.008, .0004, (784, 1248))
        transformed = sign*points + [dx, dy]
        for (x, y), z in zip(transformed, peak, strict=True):
            i, j = round(y), round(x)
            h, w = np.mgrid[i-14:i+15, j-14:j+15]
            a[i-14:i+15, j-14:j+15] += z * np.exp(-.5*((h-y)**2 + (w-x)**2) / 2.2**2)
        dest = root/f'light_{k:05}.fit'
        write_frame(dest, a)
        truths.append((sign*corners + [dx, dy], transformed))
        files.append(dest)
    maps = compare(cli, siril, root, files, 784)
    for k, (expected, stars) in enumerate(truths):
        errors = [np.linalg.norm(apply(m[k], corners) - expected, axis=1).max() for m in maps.values()]
        d = cKDTree(stars).query(starlist(root, k+1, 784))[0]
        print('Planted field', k+1, 'corner maxima', *errors, 'list median', np.median(d))
        assert np.isfinite(errors).all() and max(errors) < .05
        assert np.median(d) < .05 and len(d) >= 100
    # Non-green sites carry no centroid information. Test a clipped core,
    # different pixel phases and a mask applied on a separate array.
    y, x = np.mgrid[0:72, 0:80]
    for dx, dy in [(33.2, 35.9), (34.3, 35.2), (33.4, 34.1), (34.6, 34.8)]:
        u, v = (x-dx)/1.8, (y-dy)/2.3
        a = 300 + .3*x - .2*y + 800*np.exp(-.5*(u*u + v*v + .25*u*v))
        a[(x+y)%2 != 0] = -800
        p = measure(a, a, [34.5, 34.5])
        np.testing.assert_allclose(p, [dx, dy], atol=.001, rtol=0.)
        clipped = a.copy()
        clipped[34, 34] = 14040
        assert measure(a, clipped, p) is None
        mask(clipped, [p])
        assert measure(clipped, clipped, p) is None
    overlap = np.array([[24., 24.], [50., 47.]])
    one, two = a.copy(), a.copy()
    mask(one, overlap)
    mask(two, overlap[::-1])
    np.testing.assert_array_equal(one, two)

    # A close double can be indistinguishable after superpixel binning.
    # Both components must be tested on the actual green detector sites.
    for sign in (-1, 1):
        a = np.full((72, 80), 320.)
        for center, peak in [(33., 6400.), (37.2, 5000.)]:
            a += peak*np.exp(-.5*((x-center)**2 + (y-34+sign*(center-33))**2)/.96**2)
        assert measure(a, a, [34.5, 34.5]) is None



def stage(cli, root, paths, report):
    dark, divisor = detector.detector(paths)
    files, hidden, audit, samples = [], [], [], []
    with tempfile.TemporaryDirectory(dir=root) as temp:
        unmasked = []
        for j, src in enumerate(paths['light'], 1):
            raw, h = fits.getdata(src, header=True)
            assert h['BAYERPAT'] == 'GBRG' and h['ROWORDER'] == 'TOP-DOWN'
            assert raw.shape == (3744, 5616)
            a = (raw.astype('f4') - dark) / divisor
            if j == 1:
                fixed, held, counts, rejected = reference(a, raw)
                hidden.append(held)
                audit.append(dict(cells=counts.tolist(), reference=len(held), rejected=rejected))
            else:
                spots, scores = pairs(a, raw, fixed, held)
                hidden.append(spots[:, 2:])
                samples.extend([[j, *row] for row in spots])
                audit.append(dict(**scores, pairs=len(spots), omitted=len(held)-len(spots)))
            print('Detector light', j, audit[-1], flush=True)
            image = detector.color(a, 'GBRG', 'G') / 32768
            name = f'light_{j:05}.fit'
            write_frame(Path(temp)/name, image)
            unmasked.append(Path(temp)/name)
            mask(image, hidden[-1])
            write_frame(root/name, image)
            files.append(root/name)
            del a, raw, image
        np.savetxt(root/'positions.csv', samples, delimiter=',', header='light,x,y,u,v', comments='')
        np.savetxt(root/'held.csv', held, delimiter=',', header='x,y', comments='')
        flip_siril.write(root/'associations.json', audit)
        register(cli, unmasked, root/'green.csv')
        assert (root/'green.csv').read_bytes() == report.read_bytes(), 'Green-only mismatch'
        print('Unmasked report verified', sha(report), flush=True)
    return files, hidden, audit, np.array(samples).reshape(-1, 5)


def list_distance(points, hidden):
    assert len(points) >= 3 and np.isfinite(points).all()
    if not len(hidden):
        return None
    return float(cKDTree(points).query(hidden)[0].min())


def uncertainty(frame, distances):
    """Resample entire target exposures in pairs, keeping the same reference."""
    idx = np.unique(frame)
    totals = np.array([[np.sum(d[frame == k]**2) for d in distances] for k in idx])
    counts = np.array([np.sum(frame == k) for k in idx])
    resampled = np.random.default_rng(4332).integers(len(idx), size=(5000, len(idx)))
    rms = np.sqrt(totals[resampled].sum(axis=1)/counts[resampled].sum(axis=1)[:, None])
    return np.percentile(rms[:, 0]-rms[:, 1], [2.5, 97.5]).tolist()


def statistics(root, maps, rows, audit, exclusions):
    n = len(audit)
    result = dict(coverage={}, missing={}, wrong_orientation={}, guide_separation={})
    result['lights'] = n
    assert len(rows) and rows.shape[1] == 5 and len(exclusions) == n
    shared = np.ones(n, bool)
    for name, models in maps.items():
        valid = np.isfinite(models).all(axis=(1, 2))
        result['missing'][name] = (np.flatnonzero(~valid)+1).tolist()
        shared &= valid
        result['wrong_orientation'][name] = [j+1 for j in range(1, n)
            if valid[j] and audit[j]['pairs'] and (models[j, 0, 0] < 0) != audit[j]['turned']]
        result['guide_separation'][name] = min(r[name] for r in exclusions if r[name] is not None)
    matched = rows[shared[rows[:, 0].astype(int)-1]]
    assert len(matched)
    frame, x, y, u, v = matched.T
    corners = (abs(x-2807.5) > 1404) & (abs(y-1871.5) > 936)
    distances = {}
    for name, models in maps.items():
        prediction = np.einsum('ijk,ik->ij', models[frame.astype(int)-1],
                               np.column_stack((x, y, np.ones(len(x)))))
        d = np.hypot(u-prediction[:, 0], v-prediction[:, 1])
        assert np.isfinite(d).all()
        distances[name] = d
        result[name] = {}
        result[name]['by_light'] = [flip_siril.distribution(d[frame == k]) if (frame == k).any()
                                    else None for k in range(2, n+1)]
        result[name]['over_limit'] = [k for k, item in enumerate(result[name]['by_light'], 2)
                                      if item and item['rms'] > .5]
        for tag, mask in [('all', np.ones(len(frame), bool)), ('corners', corners)]:
            result[name][tag] = flip_siril.distribution(d[mask]) if mask.any() else None
            result['coverage'][tag] = len(np.unique(frame[mask]))
    for tag, mask in [('all', np.ones(len(frame), bool)), ('corners', corners)]:
        if mask.any():
            result[tag+'_paired_rms_difference_95'] = uncertainty(
                frame[mask], [distances[key][mask] for key in ('blood', 'siril')])
    np.savetxt(root/'residuals.csv', np.column_stack((matched, corners, *distances.values())),
               header='light,x,y,u,v,corner,'+','.join(distances), delimiter=',', comments='')
    return result


def assess(cli, root, files, hidden, audit, rows, maps):
    exclusions = []
    for j, (path, centers) in enumerate(zip(files, hidden, strict=True), 1):
        ours = flip.guides(cli, path)
        theirs = starlist(root, j, 3744)
        exclusions.append(dict(blood=list_distance(ours, centers),
                               siril=list_distance(theirs, centers)))
    flip_siril.write(root/'exclusions.json', exclusions)
    result = statistics(root, maps, rows, audit, exclusions)
    result['cli'] = sha(cli)
    result['unmasked'] = sha(root/'green.csv')
    result['masked'] = sha(root/'masked.csv')
    flip_siril.write(root/'summary.json', result)
    print('Coverage', result['coverage'], 'missing', result['missing'],
          'separation', result['guide_separation'])
    for name in maps:
        print(name, result[name]['all'], result[name]['corners'], result[name]['over_limit'])
    assert not any(result['missing'].values()) and not any(result['wrong_orientation'].values())
    assert min(result['guide_separation'].values()) > 15
    assert min(result['coverage'].values()) >= .8*(len(files)-1)
    assert result['blood']['all']['n'] >= 1000
    assert max(result['blood'][tag]['rms'] for tag in ('all', 'corners')) <= .5
    assert not result['blood']['over_limit']


def experiment(cli, siril, root, paths, report):
    sources = [p for group in paths.values() for p in group]
    before = [sha(p) for p in sources]
    try:
        files, hidden, audit, rows = stage(cli, root, paths, report)
        maps = compare(cli, siril, root, files, 3744)
        assess(cli, root, files, hidden, audit, rows, maps)
    finally:
        assert before == [sha(p) for p in sources]


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for key in ('cli', 'siril', 'out'):
        arg.add_argument(key, type=Path)
    arg.add_argument('--m17', nargs=3, type=Path, metavar=('ORIGINALS', 'TRIM', 'REPORT'))
    args = arg.parse_args()
    cli, siril, root = args.cli.resolve(), args.siril.resolve(), args.out.resolve()
    root.mkdir()
    control(cli, siril, root/'control')
    if args.m17:
        raw, trim, report = args.m17
        m17.originals(raw)
        try:
            paths = detector.raw_crops(raw, trim, m17.choose('development'))
            experiment(cli, siril, root, paths, report)
        finally:
            m17.originals(raw)


if __name__ == '__main__':
    main()
