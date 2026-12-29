"""Recompute BM-037 from saved positions and the two native transform formats.

Supply the three M17 directories, then M31 geometry and rotation. No images or
new detections are needed. Never discard an association on the basis of error.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

LEDGER = Path(__file__).resolve().parents[1]/'tracking'


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def verify(folder, record, lights):
    assert read(folder/'summary.json') == record and record['lights'] == lights
    for name, key in [('green.csv','unmasked'),('masked.csv','masked')]:
        assert hashlib.sha256((folder/name).read_bytes()).hexdigest() == record[key]
    transform = rows(folder/'masked.csv')
    lines = (folder/'light_.seq').read_text().splitlines()
    assert [int(r.split()[2]) for r in lines if r.startswith('I ')] == [1]*lights
    maps = [list(map(float,r.split(' H ')[1].split())) for r in lines if r.startswith('R0 ')]
    guides, audit = read(folder/'exclusions.json'), read(folder/'associations.json')
    assert len(transform) == len(maps) == len(audit) == len(guides) == lights
    assert [int(r['light']) for r in transform] == list(range(1,lights+1))
    assert [r['status'] for r in transform] == ['reference']+['matched']*(lights-1)
    assert maps[0] == [1,0,0,0,1,0,0,0,1]
    held = {(float(r['x']),float(r['y'])) for r in rows(folder/'held.csv')}
    assert len(held) == audit[0]['reference'] == sum(map(sum,audit[0]['cells']))
    positions = rows(folder/'positions.csv')
    residuals = rows(folder/'residuals.csv')
    area, corners = set(), set()
    seen = set()
    errors = {'blood': [], 'siril': []}
    for pos, ref in zip(positions,residuals,strict=True):
        assert all(ref[k] == v for k,v in pos.items())
        number, x, y, u, v = map(float,pos.values())
        j = int(number)-1
        assert j+1 == number and 1 <= j < lights
        assert (x,y) in held and (j,x,y) not in seen
        seen.add((j,x,y))
        r = transform[j]
        a,b,dx,dy = (float(r[k]) for k in ('a','b','dx_px','dy_px'))
        # Blood maps reference to target. Solve Siril's opposite direction
        # directly in its bottom-up coordinates, without the fitting code.
        p,q,tx,r,s,ty,g,h,k = maps[j]
        assert (g,h,k) == (0,0,1) and (p<0) == (a<0) == audit[j]['turned']
        xx, yy, det = x-tx, 3743-y-ty, p*s-q*r
        db = math.hypot(a*x-b*y+dx-u, b*x+a*y+dy-v)
        ds = math.hypot((s*xx-q*yy)/det-u, 3743-(p*yy-r*xx)/det-v)
        corner = abs(x-2807.5)>1404 and abs(y-1871.5)>936
        assert float(ref['corner']) == int(corner)
        area.add(j)
        if corner:
            corners.add(j)
        for engine, value in [('blood',db),('siril',ds)]:
            assert abs(float(ref[engine])-value) < 1e-8
            errors[engine].append((j,corner,value*value))
    assert record['coverage'] == dict(all=len(area), corners=len(corners))
    failed = []
    if 5*min(len(area),len(corners)) < 4*(lights-1):
        failed.append('coverage')
    if len(positions) < 1000:
        failed.append('pairs')
    for engine, values in errors.items():
        assert record['missing'][engine] == record['wrong_orientation'][engine] == []
        nearest = min(g[engine] for g in guides if g[engine] is not None)
        assert nearest == record['guide_separation'][engine] and nearest > 15
        result = record[engine]
        def check(sample, expected):
            assert len(sample) == expected['n']
            rms = math.sqrt(math.fsum(sample)/len(sample))
            assert abs(rms-expected['rms']) < 1e-8
            return rms
        for tag in ('all','corners'):
            if check([v for _,c,v in values if tag == 'all' or c],result[tag]) > .5:
                failed.append((engine,tag))
        over = []
        for j in range(1,lights):
            sample = [v for i,_,v in values if i == j]
            target = result['by_light'][j-1]
            assert len(sample) == audit[j]['pairs']
            if not sample:
                assert target is None
            elif check(sample,target) > .5:
                over.append(j+1)
        assert result['over_limit'] == over
        if over:
            failed.append((engine,over))
    print(lights,len(positions),len(area),len(corners),failed)
    return failed


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('folders',nargs=5,type=Path)
    p = arg.parse_args().folders
    m17 = read(LEDGER/'m17-positions.json')
    # The nominal-white pilot provided insufficient headroom even though
    # its reported summary may pass position bounds.
    verify(p[0],m17['nominal_white_only'],16)
    assert verify(p[1],m17['sensor_headroom'],16) == [('blood',[15]),('siril',[15])]
    assert not verify(p[2],m17['sensor_headroom_and_secondary'],16)
    assert verify(p[3],read(LEDGER/'m31-first.json'),44) == ['coverage']
    followup = read(LEDGER/'m31-rotation.json')
    assert not followup['failures'] and not verify(p[4],followup['summary'],44)
    for name, digest in followup['files'].items():
        assert hashlib.sha256((p[4]/name).read_bytes()).hexdigest() == digest
