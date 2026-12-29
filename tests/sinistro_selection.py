"""Verify the frozen public requests and target separation without any raw images."""
from pathlib import Path
import sys
import numpy as np
from sinistro import selection, calibrations
from sinistro_sky import reference
from sinistro_positions import epoch


def check(cache):
    # Number of inputs and of projected contacts inside the required 12 px.
    # This tangent approximation only screens catalogues. Measure on the
    # actual independent plate before using a position.
    totals = {'development': (103, 27, 45), 'validation': (81, 22, 45), 'mk': (102, 22, 0)}
    seen = set()
    for split, (count, masters, expected) in totals.items():
        rows = selection(split)
        refs = calibrations(split)
        assert len(rows) == count and len(refs) == masters
        ids = {r[0] for r in rows+refs}
        assert len(ids) == count+masters and not ids & seen
        seen.update(ids)
        assert all(r[6] == split for r in rows+refs)
        (stars, _, _, _, mid, topo, _), summary = reference(cache, split)
        assert summary['midpoints'] == count and summary['max_three_sigma_arcsec'] <= .1
        sep = []
        for t, (u, v) in zip(mid, topo[:, 1:3], strict=True):
            ra, dec = epoch(stars, t)
            sep.append(float(np.hypot((ra-u)*np.cos(np.deg2rad(v)), dec-v).min()*3600/.778))
        inside = sum(d < 12 for d in sep)
        assert inside == expected
        print(split, count, masters, 'predicted first / last / closest', sep[0], sep[-1], min(sep), 'inside', inside)
    for get in selection, calibrations:
        try:
            get('other')
        except (AssertionError, KeyError, ValueError):
            continue
        raise AssertionError('Unknown request accepted')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    check(Path(sys.argv[1]))
