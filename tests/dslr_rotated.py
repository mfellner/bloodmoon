"""BM-037 follow-up on known data. See tracking/m31.md.

Find independent anchors despite rotation and saturation. No application
guides, reported residuals, transforms or stacked outputs enter the search.
This run cannot supersede the original coverage failure.
"""
import argparse
import json
from pathlib import Path
import shutil
import tempfile

import numpy as np
from astropy.io import fits
from scipy import ndimage
from scipy.spatial import cKDTree

import dslr_night as night
import dslr_positions as positions
import dslr_quality as quality
import dslr_registration as detector
from dslr import sha
import flip
from flip_siril import write


def reference(image, raw):
    fixed, xy, band, noise = positions.detect(image)
    distances = cKDTree(xy).query(xy, k=2)[0][:, 1]
    good = (distances >= 24) & (band > 18*noise) & (band < 2400)
    cells = np.floor(xy * [6, 4] / image.shape[::-1]).astype(int)
    counts = np.zeros((4, 6), int)
    held, rejected = [], {}
    for i in np.random.default_rng(4332).permutation(np.flatnonzero(good)):
        u, v = cells[i]
        if counts[v, u] >= 8:
            continue
        center = positions.measure(image, raw, xy[i], rejected)
        if center is not None:
            held.append(center)
            counts[v, u] += 1
    assert len(held) >= 8, counts
    return fixed, np.array(held), counts, rejected


def orientation(moving, fixed):
    """Estimate a detector-only search window in quarter-resolution pixels."""
    h, w = fixed.shape
    assert moving.shape == fixed.shape
    side = min(h//4, w//6)//2
    source, target = [], []
    for y in range(h//8, h, h//4):
        for x in range(w//12, w, w//6):
            if y+side > h or x+side > w:
                continue
            region = np.s_[y-side:y+side, x-side:x+side]
            a, b = fixed[region], moving[region]
            factors = np.linalg.norm(a), np.linalg.norm(b)
            if min(factors) == 0:
                continue
            score, twice = flip.match(b/factors[1], a/factors[0])
            if score >= .25:
                source.append(complex(x-.5, y-.5))
                target.append(source[-1]+complex(*twice)/2)
    # A pure displacement remains a candidate, including the opposite
    # orientation used for the ambiguity veto.
    score, twice = flip.match(moving, fixed)
    best = score, (1.+0j, complex(*twice)/2)
    if len(source) < 3:
        return best
    z, v = np.array(source), np.array(target)
    j, k = np.triu_indices(len(z), 1)
    slopes = (v[j]-v[k])/(z[j]-z[k])

    def median(values):
        return np.median(values.real)+1j*np.median(values.imag)

    a = median(slopes)
    b = median(v-a*z)
    keep = abs(v-a*z-b) <= 1.5
    if keep.sum() < 3:
        return best
    a, b = np.linalg.lstsq(np.column_stack((z[keep], np.ones(keep.sum()))), v[keep], rcond=None)[0]
    if not .95 < abs(a) < 1.05:
        return best
    sample = ndimage.affine_transform(moving, [[a.real, a.imag], [-a.imag, a.real]],
                                      [b.imag, b.real], order=1, mode='constant', prefilter=False)
    norm = np.linalg.norm(sample)
    score = float(np.sum(fixed*sample)/norm) if norm > 0 else 0.
    return (score, (a, b)) if score > best[0] else best


def search(held, model, shape, turned):
    # At full resolution the first green pair is centered on (0.5, 0.5).
    # highpass() then averages 2 x 2 pairs, centered on (1.5, 1.5).
    assert not any(n % 4 for n in shape)
    guesses = quality.transform((held-1.5)/4, model)*4+1.5
    return np.array(shape[::-1])-1-guesses if turned else guesses


def pairs(image, raw, fixed, held):
    moving, targets, _, _ = positions.detect(image)
    direct, forward = orientation(moving, fixed)
    reverse, inverted = orientation(moving[::-1, ::-1], fixed)
    turned = reverse > direct
    result, rejected = [], {}
    if max(direct, reverse) >= .25 and abs(direct-reverse) >= .15:
        guesses = search(held, inverted if turned else forward, image.shape, turned)
        d, which = cKDTree(targets).query(guesses, k=2)
        used = set()
        for p, dist, row in zip(held, d, which, strict=True):
            if dist[0] > 8 or dist[1] < 16:
                rejected['association'] = rejected.get('association', 0) + 1
                continue
            center = positions.measure(image, raw, targets[row[0]], rejected)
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


def control():
    rng = np.random.default_rng(74102)
    h, w = 1536, 2304
    corners = np.array([[0, 0], [w-1, 0], [0, h-1], [w-1, h-1]])
    field = rng.uniform([100., 100.], [w-100., h-100.], (950, 2))
    peak = rng.uniform(270., 2400., len(field))
    center = complex(w-1, h-1)/2

    def frame(points):
        a = rng.normal(600., 8., (h, w)).astype('f4')
        for (x, y), height in zip(points, peak, strict=True):
            j, i = round(x), round(y)
            yy, xx = np.mgrid[i-10:i+11, j-10:j+11]
            a[i-10:i+11, j-10:j+11] += height*np.exp(-.5*((yy-y)**2+(xx-x)**2)/1.62**2)
        return a

    image = frame(field)
    fixed, stars, _, _ = reference(image, image)
    for sign, angle in [(1, 0.), (1, -1.35), (-1, 1.1), (-1, 0.)]:
        a = sign*np.exp(1j*np.deg2rad(angle))
        truth = a, center*(1-a)+12.6-15.35j
        # Derive a known transform in the binned, oriented coordinates.
        base = complex(1.5, 1.5)
        offset = truth[1] if sign > 0 else 2*center-truth[1]
        model = sign*a, (sign*a*base+offset-base)/4
        np.testing.assert_allclose(search(corners, model, (h, w), sign < 0),
                                   quality.transform(corners, truth), atol=1e-10, rtol=0.)
        sensor = frame(quality.transform(field, truth))
        matches, audit = pairs(sensor, sensor, fixed, stars)
        assert audit['turned'] == (sign < 0) and len(matches) >= 80, (len(matches), audit)
        errors = quality.transform(corners, quality.pose(matches))-quality.transform(corners, truth)
        maximum = float(np.linalg.norm(errors, axis=1).max())
        print('Planted sign', sign, 'degrees', angle, 'pairs', len(matches), 'corner max', maximum)
        assert maximum < .05
    # An ambiguous orientation is never evidence.
    symmetric = image+image[::-1, ::-1]
    identical, *_ = positions.detect(symmetric)
    matches, audit = pairs(symmetric, symmetric, identical, stars)
    assert not len(matches) and audit['rejected'] == {'orientation': len(stars)}


def collect(cli, groups, work, original):
    dark, divisor = detector.detector(groups)
    hidden, audit, samples, files = [], [], [], []
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        unmasked = []
        for j, src in enumerate(groups['light'], 1):
            raw, h = fits.getdata(src, header=True)
            assert h['BAYERPAT'] == 'GBRG' and h['ROWORDER'] == 'TOP-DOWN'
            assert raw.shape == (3744, 5616)
            a = (raw.astype('f4')-dark)/divisor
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
            image = detector.color(a, 'GBRG', 'G')/32768
            name = f'light_{j:05}.fit'
            positions.write_frame(Path(tmp)/name, image)
            unmasked.append(Path(tmp)/name)
            positions.mask(image, hidden[-1])
            positions.write_frame(work/name, image)
            files.append(work/name)
        np.savetxt(work/'positions.csv', samples, delimiter=',', header='light,x,y,u,v', comments='')
        np.savetxt(work/'held.csv', held, delimiter=',', header='x,y', comments='')
        write(work/'associations.json', audit)
        positions.register(cli, unmasked, work/'green.csv')
        assert (work/'green.csv').read_bytes() == original.read_bytes()
    return files, hidden, audit, np.array(samples).reshape(-1, 5)


def followup(cli, siril, raw, biases, lab):
    sources = night.sample(raw, biases)
    manifest = json.loads((lab/'inputs.json').read_text())
    tracking = Path(__file__).resolve().parents[1]/'tracking'
    assert manifest == json.loads((tracking/'m31-inputs.json').read_text())
    assert json.loads((lab/'setup.json').read_text()) == dict(
        cli=sha(cli), siril=sha(siril), incompatible=[])
    original = lab/'geometry'
    assert (original/'summary.json').read_bytes() == (tracking/'m31-first.json').read_bytes()
    night.checked(sources, manifest)
    result = lab/'rotation'
    result.mkdir()
    failures = []
    try:
        with tempfile.TemporaryDirectory(dir=result) as tmp:
            work = Path(tmp)
            groups, report = night.prepare(cli, work, sources)
            assert report.read_bytes() == (original/'registration.csv').read_bytes()
            assert (work/'quality.csv').read_bytes() == (original/'quality.csv').read_bytes()
            crops = list(map(sha, night.paths(groups)))
            try:
                files, hidden, audit, rows = collect(cli, groups, work, report)
                try:
                    maps = positions.compare(cli, siril, work, files, 3744)
                    positions.assess(cli, work, files, hidden, audit, rows, maps)
                except AssertionError as error:
                    failures.append('astrometry')
                    print('Failed independent geometry', repr(error), flush=True)
                # Retain quality measurements even when registration misses a limit.
                if min(a['pairs'] for a in audit[1:]) < 3:
                    failures.append('insufficient photometry anchors')
                else:
                    warm = lab/'pairs/warm'
                    for engine in ('blood', 'siril'):
                        ref = json.loads((warm/engine/'result.json').read_text())
                        assert sha(warm/engine/'average.fit') == ref['sha256']
                    try:
                        quality.measure(groups, work, warm, result)
                    except AssertionError as error:
                        failures.append('photometry')
                        print('Failed quality test', repr(error), flush=True)
                assert crops == list(map(sha, night.paths(groups)))
                write(result/'failures.json', failures)
            finally:
                for p in work.iterdir():
                    if p.is_file() and p.suffix in ('.csv', '.json', '.seq', '.log'):
                        assert not (result/p.name).exists()
                        shutil.copyfile(p, result/p.name)
    finally:
        night.checked(sources, manifest)
        print('Verified 85 source hashes')
    assert not failures, failures


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('paths', nargs='*', type=Path, help='CLI, Siril, RAW, bias directory and lab')
    args = arg.parse_args()
    control()
    if args.paths:
        if len(args.paths) != 5:
            arg.error('Use all five paths or none for planted controls')
        followup(*(p.resolve() for p in args.paths))
