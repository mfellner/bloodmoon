"""Count requested projection samples from M31 geometry, without reading any image.

This is a work estimate using the recorded transformations, not an instrumented
execution. It does not estimate bytes fetched from disk, time or resident memory.
"""
import argparse
import csv
from hashlib import sha256
import math
from pathlib import Path
from statistics import median

W, H, MASTERS, LIGHTS = 5616, 3744, 38, 44
PLANE = W*H
PIECE = 2097152//MASTERS
REGISTERED = '528931a59dcb382e209c606fafdcd2c70b9bc55636f61cd903012e4bd910bf15'


def inputs(path):
    assert sha256(path.read_bytes()).hexdigest() == REGISTERED
    with path.open() as f:
        rows = list(csv.DictReader(f))
    assert [int(r['light']) for r in rows] == list(range(1, LIGHTS+1))
    assert [r['status'] for r in rows] == ['reference']+['matched']*(LIGHTS-1)
    result = [tuple(float(r[k]) for k in ('a', 'b', 'dy_px')) for r in rows]
    assert all(map(math.isfinite, (x for r in result for x in r)))
    return result


def footprint(offset, tile, poses):
    # Include the bilinear neighbor and both Bayer support rows.
    y, end = offset//W, (min(offset+tile, PLANE)-1)//W
    for a, b, dy in poses:
        low = min(0., b*(W-1))+min(a*y, a*end)+dy
        high = max(0., b*(W-1))+max(a*y, a*end)+dy
        first = max(0, min(H-1, int(low))-1)
        past = min(H, max(0, int(high))+3)
        yield first*W, past*W


def cost(tile, poses, span):
    cache = {}
    misses = samples = 0
    occupancy = []
    # In a Bayer job the three output planes address the same detector.
    for _ in range(3):
        for offset in range(0, PLANE, tile):
            requested = set()
            for at, stop in footprint(offset, tile, poses):
                while at < stop:
                    base = at//span*span
                    start = base + (at-base)//PIECE*PIECE
                    end = min(start+PIECE, base+span, PLANE)
                    assert base <= start <= at < end
                    requested.add(base)
                    if base not in cache:
                        if len(cache) == 8:
                            del cache[next(iter(cache))]
                        cache[base] = set()
                    if start not in cache[base]:
                        cache[base].add(start)
                        misses += 1
                        samples += (end-start)*MASTERS
                    at = end
            occupancy.append(len(requested))
    return dict(tile=tile, span=span, typical=median(occupancy), peak=max(occupancy),
                misses=misses, samples=samples)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('report', type=Path)
    poses = inputs(arg.parse_args().report)
    for size in (65536, 2097152//(LIGHTS+MASTERS)):
        old = cost(size, poses, PIECE)
        new = cost(size, poses, 131072)
        print('Old', old)
        print('Banded', new)
        assert new['samples'] < old['samples'] and new['misses'] < old['misses']
