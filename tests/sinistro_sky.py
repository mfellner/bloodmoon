"""Reproduce the fixed public Sinistro sky references without retrieving any exposures."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode

from astropy.time import Time, TimeDelta
import numpy as np
from scipy.spatial import cKDTree

from apophis_positions import COLUMNS, GAIA, PUBLIC, horizon, location, self_test
from flip_siril import write
from sinistro import REQUESTS, selection
from standards import fetch, verified_file


FIELDS = {
    'development': ('fa03', '268.84 +6.93', 1705,
                    '48f6a11b83ffccafd97d30a45c98e03f766429e5474e1b613270c57d4c04c00a',
                    '87ef0ca427ccfaba385224001736ed3a998f0cf7da3bc0456e4ad5981f05f686'),
    'mk': ('fa20', '11.361 +44.417', 519,
           '0d991e5241e5373d1a846ee9da287bda712ca554b08e66529e3776a4e49baf27',
           '1f0c2510962c8a9c9bef6811b50dc6bb394f870a0cd77af7ff3a3b3e2338dfe7'),
    'validation': ('fa20', '268.98 +5.99', 1771,
                   '94e551c8f07d20c2c00e5649f69151af7f0cec4fcd39d971a9fb0e1113b47c82',
                   '1f0c2510962c8a9c9bef6811b50dc6bb394f870a0cd77af7ff3a3b3e2338dfe7')
}
KEYS = ('LONGITUD', 'LATITUDE', 'HEIGHT')


def site_for(cache, split, download):
    camera, _, _, _, digest = FIELDS[split]
    first = selection(split)[0][0]

    def get():
        packet = json.loads(fetch(f'https://archive-api.lco.global/frames/{first}/headers/', 1048576, 60))
        metadata = packet['data']
        return json.dumps({k: metadata[k] for k in (*KEYS, 'INSTRUME')}).encode()

    def parse(data):
        h = json.loads(data)
        assert h['INSTRUME'] == camera
        coords = [float(h[k]) for k in KEYS]
        assert hashlib.sha256(json.dumps(coords).encode()).hexdigest() == digest
        return location(h)

    # Only the public observatory location identified above can be queried.
    return parse(verified_file(cache/f'{first}.json', download, 1048576, get, parse))


def catalogue(cache, split, download):
    camera, center, count, checksum, _ = FIELDS[split]
    args = {**GAIA, '-c': center, '-c.rd': .18, '-out.max': 50000}
    limit = 11000000

    def parse(data):
        lines = [s for s in data.decode().splitlines() if not s.startswith('#') and s.strip()]
        assert len(lines) == count+3 and lines[0].split('\t') == COLUMNS.split(',')
        rows = sorted(lines[3:], key=lambda l: int(l.split('\t')[0]))
        assert len({l.split('\t')[0] for l in rows}) == count
        canonical = ('\n'.join(lines[:3]+rows)+'\n').encode()
        assert hashlib.sha256(canonical).hexdigest() == checksum
        return np.array([[float(s) if s.strip() else np.nan for s in row.split('\t')[1:]] for row in rows])

    key = REQUESTS[split][1] if split == 'mk' else camera
    data = verified_file(cache/f'gaia2-{key}.tsv', download, limit,
                         lambda: fetch(PUBLIC+urlencode(args), limit, 120), parse)
    table = parse(data)
    assert np.isfinite(table[:, :2]).all() and table.shape == (count, 11)
    ra, dec = np.deg2rad(table[:, :2].T)
    sphere = np.column_stack((np.cos(dec)*np.cos(ra), np.cos(dec)*np.sin(ra), np.sin(dec)))
    near = cKDTree(sphere).query(sphere, k=2)[0][:, 1]
    ok = np.isfinite(table).all(axis=1) & (near > 2*np.sin(np.deg2rad(15./3600)/2))
    ok &= (table[:, 9] < 1.4) & (abs(table[:, 8]) < 10)
    ok &= np.max(table[:, [2, 3, 6, 7]], axis=1) <= 1.
    controls = ok & (table[:, 10] >= 12) & (table[:, 10] <= 15.5)
    guide = (table[:, 10] > 15.5) & (table[:, 10] < 17.5)
    assert not np.any(controls & guide)
    return table, controls, guide


def ephemerides(cache, split, download):
    site = site_for(cache, split, download)
    rows = selection(split)
    plan = [dict(DATE_OBS=r[2], EXPTIME=r[3]) for r in rows]
    blocks, times, receipts = [], [], []
    for j in range(0, len(plan), 36):
        target = REQUESTS[split][0]
        name = target.split()[-1].lower()+'-'+str(rows[j][0])
        coords = []
        for observer in (site, None):
            mid, points, record = horizon(cache, name, plan[j:j+36], observer, download, target=target+';')
            assert record['orbit'] == ('JPL#47' if split == 'mk' else 'JPL#103')
            coords.append(points)
            receipts.append(dict(first=rows[j][0], geocenter=observer is None, **record))
        assert np.array_equal(coords[0][:, 0], coords[1][:, 0])
        times.extend(mid.utc.isot)
        blocks.append(np.stack(coords))
    result = np.concatenate(blocks, axis=1)
    assert result.shape == (2, len(rows), 8) and np.all(np.diff(result[0, :, 0]) > 0)
    # Construct exact midpoints again, keeping sub-millisecond precision.
    stamps = Time([r['DATE_OBS'].rstrip('Z') for r in plan], format='isot', scale='utc')
    stamps = stamps+TimeDelta([r['EXPTIME']/2 for r in plan], format='sec')
    assert list(stamps.utc.isot) == times and np.max(np.abs(stamps.utc.jd-result[0, :, 0]))*86400 <= .0002
    return site, stamps, result[0], result[1], receipts


def reference(cache, split, download=False):
    stars, controls, guide = catalogue(cache, split, download)
    site, mid, topo, geo, records = ephemerides(cache, split, download)
    camera, _, _, digest, _ = FIELDS[split]
    summary = dict(camera=camera, catalogue=digest, stars=len(stars), controls=int(controls.sum()),
                   guide=int(guide.sum()), midpoints=len(mid), records=records,
                   max_three_sigma_arcsec=float(np.max(np.linalg.norm(topo[:, 6:8], axis=1))))
    receipt = '2024-mk-sky.json' if split == 'mk' else '2024-on-sky.json'
    saved = Path(__file__).resolve().parents[1]/'tracking'/receipt
    if saved.is_file():
        assert json.loads(saved.read_bytes())[split] == summary
    return (stars, controls, guide, site, mid, topo, geo), summary


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cache', type=Path)
    arg.add_argument('output', type=Path)
    arg.add_argument('--fetch', action='store_true')
    arg.add_argument('--mk', action='store_true', help='Use the independent 2024 MK request')
    a = arg.parse_args()
    a.cache.mkdir(exist_ok=True)
    self_test()
    receipts = {}
    for split in (['mk'] if a.mk else ['development', 'validation']):
        _, summary = reference(a.cache, split, a.fetch)
        receipts[split] = summary
        print(split, summary['stars'], summary['controls'], summary['guide'],
              summary['midpoints'], summary['max_three_sigma_arcsec'])
    write(a.output, receipts)
