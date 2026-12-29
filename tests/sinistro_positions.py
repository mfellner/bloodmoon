"""Audit Sinistro positions against locked astrometry, independent of both applications."""
import argparse
from collections import Counter
from pathlib import Path
import warnings

from astropy.coordinates import SkyCoord
from astropy.time import Time, TimeDelta
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np

from apophis_positions import assess, controls, fit_peak, location, self_test, stats, summary, to_pixel
from sinistro_plate import Corrected, NoPlate, peaks, solve
from sinistro_reference import frame, gain_map, inventory, masters, section, verify
from sinistro_sky import reference
from standards import sha, write


def epoch(stars, mid):
    dt = mid.tt.jyear-2016.
    ra = stars[:, 0]+dt*np.nan_to_num(stars[:, 4])/(3.6e6*np.cos(np.deg2rad(stars[:, 1])))
    dec = stars[:, 1]+dt*np.nan_to_num(stars[:, 5])/3.6e6
    return ra, dec


def measure(row, image, sky, i, first):
    h, z, error, mask, limit = image
    stars, isolated, guides, site, times, topo, geo = sky
    mid = times[i]
    assert location(h) == site and h['EXPTIME'] == row[3] and h['TIMESYS'] == 'UTC'
    assert Time(h['DATE-OBS'], scale='utc')+TimeDelta(row[3]/2, format='sec') == mid
    assert (h['CTYPE1'], h['CTYPE2']) == ('RA---TAN', 'DEC--TAN')
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', FITSFixedWarning)
        nominal = WCS(h)
    ra, dec = epoch(stars, mid)
    u, v = topo[i, 1:3]
    catalog = to_pixel(nominal, ra[guides], dec[guides]).T
    # Retain the original WCS, center, orientation and exclusion geometry.
    # Only the observations and the final plate use section coordinates.
    offset = np.array([0, (1024-z.shape[0])//2])
    transform, fit = solve(catalog, peaks(z)+offset, to_pixel(nominal, u, v))
    plate = Corrected(nominal, lambda points: transform(points)-offset)
    if i == 0:
        first = plate
    xy = to_pixel(plate, u, v)
    held = controls(stars[isolated], mid, plate, xy, z, error, mask, limit)
    obj = fit_peak(z, error, mask, xy, limit, True)
    if isinstance(obj, dict):
        obj['distance'] = float(np.hypot(obj['dx'], obj['dy']))
    nearest = np.min(np.linalg.norm(to_pixel(plate, ra, dec).T-xy, axis=1))
    parallax = SkyCoord(u, v, unit='deg').separation(SkyCoord(*geo[i, 1:3], unit='deg')).arcsec
    magnification = np.sqrt(abs(np.linalg.det(np.asarray(fit['matrix'])[:2])))
    record = dict(id=row[0], seconds=float((mid-times[0]).sec), guide=fit, predicted=list(xy),
                  in_first=None if first is None else list(to_pixel(first, u, v)),
                  parallax=float(parallax), scale=float(plate.scale/magnification),
                  rate=list(topo[i, 3:5]), three_sigma=list(topo[i, 6:8]),
                  nearest=float(nearest), controls=held, target=obj,
                  masked=int(mask.sum()), sky_median=float(np.median(z)),
                  valid_min=float(z[~mask].min()), valid_max=float(z[~mask].max()))
    return record, first


def evaluate(raw, rows, ref, gains, sky, receipts):
    obs = receipts['records']
    report = dict(local=[p for p in obs if not p['geocenter']],
                  geocenter=[p for p in obs if p['geocenter']], frames=[], failures=[])
    first = None
    for i, row in enumerate(rows):
        try:
            image = frame(raw, row, ref, gains)
            item, first = measure(row, image, sky, i, first)
            issues = assess(item)
        except NoPlate as problem:
            item = dict(id=row[0], problem=str(problem))
            issues = [[row[0], str(problem)]]
        report['frames'].append(item)
        report['failures'].extend(issues)
        print(row[0], item.get('controls', {}).get('count', 0), 'controls',
              [s for _, s in issues] or 'OK', flush=True)
    return report


def metrics(report):
    frames = report['frames']
    failures = report['failures']
    good = [f for f in frames if 'guide' in f]
    if len(good) == len(frames):
        result = summary(report)
    else:
        result = dict(frames=len(frames), failures=failures)
    result['failed_frames'] = len({i for i, _ in failures})
    result['counts'] = dict(Counter(reason for _, reason in failures))
    result['plates'] = len(good)
    if good:
        for key in ('rms', 'matches', 'nearest_to_target'):
            result['guide_'+key] = stats([f['guide'][key] for f in good])
        result['parity'] = dict(Counter(f['guide']['parity'] for f in good))
        result['sky_median'] = stats([f['sky_median'] for f in good])
        result['masked'] = stats([f['masked'] for f in good])
    return result


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for k in ('raw', 'cache', 'lights', 'calibrations', 'output'):
        arg.add_argument(k, type=Path)
    arg.add_argument('--split', choices=['development', 'validation', 'mk'], default='development')
    arg.add_argument('--common-section', action='store_true',
                     help='allow exactly the two failed outside rows documented for 2024 ON')
    a = arg.parse_args()
    a.output.mkdir()
    self_test()
    sky, catalog = reference(a.cache, a.split)
    rows, refs, records = inventory(a.raw, a.split, a.lights, a.calibrations)
    ref, edge = masters(a.raw, refs, a.common_section)
    gain = section(gain_map(records[0]['gains']), edge)
    print('Independent detector shape', ref.flat.shape, 'excluded outside rows per side', edge, flush=True)
    result = evaluate(a.raw, rows, ref, gain, sky, catalog)
    result['edge'] = edge
    verify(a.raw, rows+refs, records)
    assert [r['id'] for r in result['frames']] == [r[0] for r in rows]
    score = metrics(result)
    score.update(split=a.split, edge=edge, flat_norm=ref.mean, sources=[sha(a.lights), sha(a.calibrations)])
    write(a.output, 'positions', result)
    score['positions'] = sha(a.output/'positions.json')
    write(a.output, 'metrics', score)
    print(score['plates'], 'plates,', score['failed_frames'], 'failed positions', score['counts'])
    if result['failures']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
