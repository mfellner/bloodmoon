"""Independent signed arithmetic, masked positions and flux for NGC 896."""
import json
from pathlib import Path
import tempfile

import numpy as np
from astropy.io import fits
from scipy import ndimage
from scipy.spatial import cKDTree

from apophis_means import ulps
from dslr import sha
import dslr_positions as positions
from dslr_quality import flux, fwhm, metrics, pose, transform
from dslr_registration import master, read_report
import flip
from flip_siril import distribution, flat_scales, models, write
from flip_quality import ratios, scatter


def calibrated(group):
    bias, dark = master(group['B']), master(group['D'])
    flat = master(group['F'])-bias
    assert flat.min() > 0
    scales = flat_scales(flat)
    divisor = (flat.astype('f8')/scales['whole']).astype('f4')
    data, saturated = [], []
    for path in group['L']:
        raw, h = fits.getdata(path, header=True)
        assert h['NSUBREAD'] == 1 and raw.shape == (2400, 2400)
        data.append((raw.astype('f4')-dark)/divisor)
        saturated.append(raw >= min(h['SATURATE'], h['MAXLIN']))
    return data, saturated, scales


def average(planes, transforms):
    total = np.zeros(planes[0].shape)
    count = np.zeros_like(total, 'u2')
    for image, row in zip(planes, transforms, strict=True):
        assert image.shape == total.shape and np.isfinite(image).all()
        assert np.isfinite(row).all()
        a, b, x, y = row
        if not (a == 1 and b == 0 and x == 0 and y == 0):
            image = ndimage.affine_transform(image, [[a, b], [-b, a]], [y, x], order=1,
                                             mode='constant', cval=np.nan, prefilter=False)
        valid = np.isfinite(image)
        np.add(total, image, out=total, where=valid)
        count += valid
    assert count.min() >= 1 and count.max() == len(planes)
    return (total/count).astype('f4'), [int(count.min()), int(count.max())]


def product(path):
    assert json.loads((path/'result.json').read_text())['sha256'] == sha(path/'average.fit')
    a = fits.getdata(path/'average.fit')
    assert a.shape == (2400, 2400) and np.isfinite(a).all()
    return a.astype('f4')


def compare(truth, actual):
    assert truth.shape == actual.shape and np.isfinite(truth).all() and np.isfinite(actual).all()
    difference = abs(truth.astype('f8')-actual)
    rank = ulps(truth, actual)
    return dict(count=int(rank.size), exact=int((rank == 0).sum()), over_one=int((rank > 1).sum()),
                max_ulp=int(rank.max()), mean_abs=float(difference.mean()), max_abs=float(difference.max()),
                p99=float(np.percentile(difference, 99)), negative=int((actual < 0).sum()),
                missing_negative=int(((truth < 0) & (actual >= 0)).sum()))


def samples(group, planes, scales, audit, warm, root):
    rows = read_report(audit/'registration.csv', len(planes))
    sequence = warm/'siril/pp_light_.seq'
    both = models(audit/'registration.csv', sequence, planes[0].shape[0])
    assert np.isfinite(both['siril']).all()
    report = {}
    for name, folder, registration in [('unaligned', audit, np.tile([1., 0., 0., 0.], (len(planes), 1))),
                                        ('registered', warm, rows)]:
        expected, coverage = average(planes, registration)
        ours = product(folder/'blood')
        theirs = product(folder/'siril')
        assert 0 < float(np.max(theirs)) < 2
        # The normalization is prescribed by the input flat, never inferred
        # from master photometry. Check against the first calibrated light.
        scale = 65535.*scales['whole']/scales['center']
        first = fits.getdata(folder/'siril/pp_light_00001.fit').astype('f8')*scale
        residual = abs(first-planes[0])
        high = planes[0] > 80
        factor = float(np.median(first[high]/planes[0][high]))
        siril = (theirs.astype('f8')*scale).astype('f4')
        item = dict(coverage=coverage, normalization_ratio=factor, siril_to_adu=scale,
                    siril_first_median_abs=float(np.median(residual)),
                    siril_first_max_abs=float(residual.max()),
                    blood=compare(expected, ours), siril_on_common_grid=compare(expected, siril))
        corrected, aligned = [], []
        for i, detector in enumerate(planes, 1):
            calibrated = fits.getdata(folder/'siril'/f'pp_light_{i:05}.fit')
            corrected.append(compare(detector, (calibrated.astype('f8')*scale).astype('f4')))
            if name == 'registered':
                calibrated = fits.getdata(folder/'siril'/f'r_pp_light_{i:05}.fit')
            assert calibrated.shape == detector.shape and np.isfinite(calibrated).all()
            aligned.append(calibrated.astype('f4'))
        item['siril_lights'] = corrected
        # Independently average the exact planes that went into Siril's
        # integration. Keep zero padding here and measure edge effects separately.
        replay = np.mean(aligned, axis=0, dtype='f8').astype('f4')
        item['siril_vs_own_planes'] = compare(replay, theirs)
        if name == 'registered':
            m = both['siril']
            np.testing.assert_allclose(m[:, 0, 0], m[:, 1, 1], atol=1e-6, rtol=0.)
            np.testing.assert_allclose(m[:, 1, 0], -m[:, 0, 1], atol=1e-6, rtol=0.)
            expected_siril, _ = average(planes, np.column_stack((m[:, 0, 0], m[:, 1, 0], m[:, :2, 2])))
            item['siril_on_reported_grid'] = compare(expected_siril, siril)
        report[name] = item
        print(name, item, flush=True)
    write(root/'samples.json', report)
    return report


def detect(a):
    return flip.detections(a, np.empty((0, 2)))


def clean(a, saturated, xy):
    x, y = np.rint(xy).astype(int)
    if min(x, y, a.shape[1]-1-x, a.shape[0]-1-y) < 24:
        return None
    if saturated[y-10:y+11, x-10:x+11].any():
        return None
    center = flip.measure(a, x, y)
    if center is None or min(*center, *(np.array(a.shape[::-1])-1-center)) < 22:
        return None
    return center


def reference(plane, saturated):
    peaks = detect(plane)
    tree = cKDTree(peaks)
    d = tree.query(peaks, k=2)[0][:, 1]
    counts = np.zeros((5, 5), int)
    points = []
    skipped = 0
    for i in np.random.default_rng(4332).permutation(np.flatnonzero(d >= 24)):
        x, y = np.minimum(4, peaks[i]*5//np.array(plane.shape[::-1]))
        if counts[y, x] >= 6:
            continue
        center = clean(plane, saturated, peaks[i])
        if center is None:
            skipped += 1
            continue
        points.append(center)
        counts[y, x] += 1
    assert len(points) >= 12, counts
    y, x = np.mgrid[40:plane.shape[0]-39:40, 40:plane.shape[1]-39:40]
    grid = np.column_stack((x.ravel(), y.ravel()))
    blank = grid[tree.query(grid)[0] > 22]
    meta = dict(peaks=len(peaks), counts=counts.tolist(), rejected=skipped, held=len(points))
    return np.array(points), blank, meta


def associate(planes, saturated):
    fixed = flip.highpass(planes[0])
    held, blanks, audit = reference(planes[0], saturated[0])
    centers = [held]
    record = [audit]
    for plane, bad in zip(planes[1:], saturated[1:], strict=True):
        moving = flip.highpass(plane)
        score, shift = flip.match(moving, fixed)
        reverse, _ = flip.match(moving[::-1, ::-1], fixed)
        assert score >= .25 and score-reverse >= .15
        peaks = detect(plane)
        tree = cKDTree(peaks)
        distance, idx = tree.query(held+shift, k=2)
        points = np.full_like(held, np.nan)
        used, ambiguous, failed = set(), 0, 0
        for i, (d, row) in enumerate(zip(distance, idx, strict=True)):
            if d[0] > 8 or d[1] < 16:
                ambiguous += 1
                continue
            center = clean(plane, bad, peaks[row[0]])
            if center is None:
                failed += 1
                continue
            assert row[0] not in used
            used.add(row[0])
            points[i] = center
        assert len(used)+ambiguous+failed == len(held) and len(used) >= 3
        centers.append(points)
        ok = np.isfinite(points).all(axis=1)
        prediction = pose(np.column_stack((held[ok], points[ok])))
        grid = transform(blanks, prediction)
        inside = ((grid >= 22) & (grid < np.array(plane.shape[::-1])-22)).all(axis=1)
        blanks = blanks[inside & (tree.query(grid)[0] > 22)]
        record.append(dict(correlation=score, reversed=reverse, shift=shift.tolist(),
                           matched=len(used), ambiguous=ambiguous, rejected=failed))
    print('Independent positions', record, 'blank', len(blanks), flush=True)
    return np.array(centers), blanks, record


def astrometry(cli, siril, root, planes, positions_by_light):
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        folder = Path(tmp)
        files, omitted = [], []
        for i, (a, xy) in enumerate(zip(planes, positions_by_light, strict=True), 1):
            points = xy[np.isfinite(xy).all(axis=1)]
            image = a/65536.
            positions.mask(image, points)
            file = folder/f'light_{i:05}.fit'
            positions.write_frame(file, image)
            saved = fits.getdata(file)
            np.testing.assert_array_equal(saved, image)
            for x, y in np.rint(points).astype(int):
                assert np.ptp(saved[y-1:y+2, x-1:x+2]) == 0
            omitted.append(points)
            files.append(file)
        maps = positions.compare(cli, siril, folder, files, planes[0].shape[0])
        (folder/'masked.csv').rename(root/'masked.csv')
        (folder/'light_.seq').rename(root/'masked.seq')
        result = {}
        values = []
        for name, transforms in maps.items():
            assert np.isfinite(transforms).all()
            separation = []
            offsets = []
            per_light = []
            for j, (matrix, hidden) in enumerate(zip(transforms, omitted, strict=True)):
                points = (flip.guides(cli, files[j]) if name == 'blood'
                          else positions.starlist(folder, j+1, planes[j].shape[0]))
                separation.append(positions.list_distance(points, hidden))
                if not j:
                    continue
                actual = positions_by_light[j]
                keep = np.isfinite(actual).all(axis=1)
                ref = positions_by_light[0, keep]
                diff = np.linalg.norm(positions.apply(matrix, ref)-actual[keep], axis=1)
                per_light.append(distribution(diff))
                offsets.extend(diff)
            values.append(np.array(offsets))
            result[name] = dict(by_light=per_light, min_separation=min(separation))
    coords = np.vstack([positions_by_light[0, np.isfinite(xy).all(axis=1)]
                        for xy in positions_by_light[1:]])
    corner = (np.abs(coords-1199.5) > 600).all(axis=1)
    assert corner.any()
    for name, errors in zip(maps, values, strict=True):
        result[name].update(all=distribution(errors), corners=distribution(errors[corner]))
    # Stars on the same exposure share an orientation fit. Resample whole targets.
    ids = np.concatenate([np.full(np.isfinite(a).all(axis=1).sum(), i)
                          for i, a in enumerate(positions_by_light[1:])])
    result['paired_rms_difference_95'] = positions.uncertainty(ids, values)
    print('Masked positions', result, flush=True)
    write(root/'positions.json', result)
    return result


def aperture_results(planes, centers, blanks, warm, factor, root):
    usable = np.isfinite(centers).all(axis=(0, 2))
    locations = centers[:, usable]
    contributions = np.array([[flux(a[None], p)[0] for p in stars]
                              for a, stars in zip(planes, locations, strict=True)])
    reference = contributions.mean(axis=0)
    good = reference > 0
    points = locations[0, good]
    truth = reference[good]
    assert len(truth) >= 12 and len(blanks) >= 50, (len(truth), len(blanks))
    report = dict(held=len(usable), common=int(usable.sum()), stars=len(truth), blanks=len(blanks))
    stacks, backgrounds = [], []
    for name, scale in (('blood', 1.), ('siril', factor)):
        a = product(warm/name).astype('f8')*scale
        stars = np.array([flux(a[None], p)[0] for p in points])
        sky = np.array([flux(a[None], p)[0] for p in blanks])
        levels = np.array([np.median(a[y-16:y+16, x-16:x+16]) for x, y in blanks])
        widths = np.array([fwhm(a, p) for p in points])
        assert np.isfinite(widths).all() and (stars > 0).all(), 'Require all common stars'
        magnitude = -2.5*np.log10(stars/truth)
        report[name] = dict(adu_scale=scale, flux_bias=float(np.mean(stars/truth-1)),
                            magnitudes=metrics(magnitude), width=float(np.median(widths)),
                            snr=float(np.median(stars)/scatter(sky)), sky=float(np.median(levels)),
                            sky_scatter=float(scatter(levels)), blank_sigma=float(scatter(sky)))
        np.savetxt(root/(name+'.csv'), np.column_stack((points, truth, stars, widths)),
                   delimiter=',', header='x,y,detector,master,fwhm', comments='')
        stacks.append(np.column_stack((stars, widths)))
        backgrounds.append(sky)
    report['paired_95'] = ratios(*stacks, *backgrounds)
    print('Quality', report, flush=True)
    write(root/'quality.json', report)
    return report


def run(cli, siril, group, audit, warm, root):
    root.mkdir()
    planes, saturation, scales = calibrated(group)
    write(root/'scales.json', scales)
    report = samples(group, planes, scales, audit, warm, root)
    centers, blank, choices = associate(planes, saturation)
    write(root/'choices.json', choices)
    positions_report = astrometry(cli, siril, root, planes, centers)
    metrics = aperture_results(planes, centers, blank, warm,
                               report['registered']['siril_to_adu'], root)
    assert all(v['blood']['over_one'] == 0 and v['blood']['missing_negative'] == 0
               for v in report.values())
    assert all(abs(v['normalization_ratio']-1.) < .001 for v in report.values())
    assert min(positions_report[k]['min_separation'] for k in ('blood', 'siril')) > 15
    ours = positions_report['blood']
    assert max(r['rms'] for r in [ours['all'], ours['corners'], *ours['by_light']]) <= .5
    assert abs(metrics['blood']['flux_bias']) <= .01
    assert metrics['blood']['magnitudes']['rms'] <= .05


def control():
    from scipy.ndimage import shift
    rng = np.random.default_rng(4332)
    a = rng.normal(size=(144, 152)).astype('f4')
    b = rng.normal(size=a.shape).astype('f4')
    expected = shift(b, (3.125, -2.25), order=1, mode='constant', cval=np.nan, prefilter=False)
    keep = np.isfinite(expected)
    truth = a.copy()
    truth[keep] = (a[keep].astype('f8')+expected[keep])/2
    got, coverage = average([a, b], [[1., 0., 0., 0.], [1., 0., 2.25, -3.125]])
    assert coverage == [1, 2] and (truth < 0).any()
    assert compare(truth, got)['exact'] == a.size
    assert compare(truth, np.maximum(got, 0.))['missing_negative'] == int((truth < 0).sum())
    corrupt = b.copy()
    corrupt[0, 1] = np.nan
    try:
        average([a, corrupt], [[1., 0., 0., 0.]]*2)
    except AssertionError:
        pass
    else:
        raise AssertionError('Cannot treat a damaged sensor input as missing overlap')
    points = rng.uniform(55, 1145, (290, 2))
    light = rng.normal(100., 2., (1200, 1200)).astype('f4')
    for u, v in points:
        r, s = round(v), round(u)
        yy, xx = np.mgrid[r-14:r+15, s-14:s+15]
        light[r-14:r+15, s-14:s+15] += 580*np.exp(-.5*((xx-u)**2+(yy-v)**2)/1.8**2)
    series = [light, np.roll(light, [6, -8], axis=(0, 1)), np.roll(light, [-2, 4], axis=(0, 1))]
    centers, blanks, _ = associate(series, [a >= 60000 for a in series])
    assert len(blanks) >= 50
    for target, delta in zip(centers[1:], [[-8, 6], [4, -2]], strict=True):
        ok = np.isfinite(target).all(axis=1)
        assert ok.sum() > 50
        np.testing.assert_allclose(target[ok], centers[0, ok]+delta, atol=.05, rtol=0.)
    print('Signed sampling and independent positions verified')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    control()
