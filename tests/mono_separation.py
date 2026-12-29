"""Audit every returned guide near the NGC 896 masks, without refitting or culling."""
import argparse
import json
from pathlib import Path

from astropy.io import fits
import numpy as np
from scipy.spatial import cKDTree

from dslr import sha
import dslr_night as common
import dslr_positions as positions
import flip
from flip_siril import write
import mono_night as night
import mono_quality as quality


def inspect(points, xy, image):
    dist, index = cKDTree(xy).query(points)
    collisions = []
    for i in np.flatnonzero(dist <= 15):
        p = xy[index[i]]
        x, y = np.rint(p).astype(int)
        area = image[y-16:y+17, x-16:x+17]
        # Adjacent median fills can overlap. Report full and central regions.
        collisions.append(dict(guide=points[i].tolist(), withheld=p.tolist(), separation=dist[i],
                               levels=len(np.unique(area)), central=len(np.unique(area[9:24, 9:24]))))
    return dict(guides=len(points), minimum=dist.min(), within=collisions)


def main(a):
    lock = json.loads((a.lab/'setup.json').read_bytes())
    assert sha(a.cli) == lock['cli'] and sha(a.siril) == lock['siril']
    assert lock['scripts'] == night.script_hashes() and sha(a.receipt) == lock['receipt']
    group, controls = night.verify_sources(a.raw, lock['split'], a.receipt)
    all_files = common.paths(group)+controls
    assert lock['sha256'] == list(map(sha, all_files))
    night.require_audit(a.lab)
    night.require_pairs(a.lab)
    src = a.lab/'quality'
    planes, saturation, _ = quality.calibrated(group)
    centers, _, choices = quality.associate(planes, saturation)
    assert choices == json.loads((src/'choices.json').read_bytes())
    a.out.mkdir()
    files, omitted = [], []
    for j, (pixels, xy) in enumerate(zip(planes, centers, strict=True), 1):
        kept = xy[np.isfinite(xy).all(axis=1)]
        image = pixels/65536.
        positions.mask(image, kept)
        file = a.out/f'light_{j:05}.fit'
        positions.write_frame(file, image)
        np.testing.assert_array_equal(fits.getdata(file), image)
        files.append(file)
        omitted.append(kept)
    positions.compare(a.cli, a.siril, a.out, files, planes[0].shape[0])
    assert sha(a.out/'masked.csv') == sha(src/'masked.csv')
    previous = json.loads((src/'positions.json').read_bytes())
    report = {}
    for key in ('blood', 'siril'):
        rows = []
        for j, (f, xy) in enumerate(zip(files, omitted, strict=True), 1):
            image = fits.getdata(f)
            points = flip.guides(a.cli, f) if key == 'blood' else positions.starlist(a.out, j, len(image))
            rows.append(inspect(points, xy, image))
        value = min(r['minimum'] for r in rows)
        print(key, 'minimum', value, 'in masks', [len(r['within']) for r in rows])
        assert abs(previous[key]['min_separation']-value) < 1e-8
        report[key] = rows
    write(a.out/'collision.json', report)
    assert lock['sha256'] == list(map(sha, all_files))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for k in ('cli', 'siril', 'raw', 'receipt', 'lab', 'out'):
        arg.add_argument(k, type=lambda s: Path(s).resolve())
    main(arg.parse_args())
