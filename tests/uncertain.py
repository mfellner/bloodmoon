"""Cross-check uncertain orientations with independent Astroalign defaults.

This is diagnostic only. Never count these fitted positions as held out.
Astroalign uses randomized sampling. Keep all five trials, including errors.
"""
import csv
from pathlib import Path
import sys

import astroalign
from astropy.io import fits
import numpy as np

from reserved import NIGHTS, digest


def run(root, gate, dest):
    import json
    manifest = gate/'inventory.json'
    assert digest(manifest) == NIGHTS['wasp11'][0]
    files = [(root/n, sha) for n, sha, kind, *_ in json.loads(manifest.read_text())
             if kind == 'Light Frame']
    with (gate/'orientation.csv').open() as f:
        uncertain = [int(r['light']) for r in csv.DictReader(f) if r['orientation'] == 'uncertain']
    assert uncertain == [97, 98]
    with (gate/'similarity.csv').open() as f:
        rows = list(csv.DictReader(f))

    def image(index):
        p, sha = files[index-1]
        assert digest(p) == sha
        return fits.getdata(p).astype('f4')

    ref = image(1)
    h, w = ref.shape
    grid = np.array([[x, y] for x in (0, (w-1)/2, w-1) for y in (0, (h-1)/2, h-1)])
    print('Astroalign', astroalign.__version__)
    with dest.open('x') as table:
        writer = csv.writer(table)
        writer.writerow(['light', 'trial', 'pairs', 'angle_deg', 'rms_px', 'median_delta_px', 'max_delta_px'])
        # Include the two neighbors and the first inverted exposure.
        for light in [96, *uncertain, 99, 227]:
            target = image(light)
            trials = []
            for n in range(5):
                try:
                    model, (r, t) = astroalign.find_transform(ref, target)
                except (astroalign.MaxIterError, ValueError):
                    writer.writerow([light, n, 0])
                    continue
                rms = np.mean(((model(r)-t)**2).sum(axis=1))**0.5
                row = rows[light-1]
                a, b, x, y = [float(row[k]) for k in ('a', 'b', 'dx_px', 'dy_px')]
                delta = np.linalg.norm(model(grid)-(grid @ [[a, b], [-b, a]]+[x, y]), axis=1)
                result = [len(r), np.degrees(model.rotation), rms, np.median(delta), delta.max()]
                writer.writerow([light, n, *result])
                trials.append(result)
            print('Light', light, 'successes', len(trials), 'range',
                  np.round([np.min(trials, axis=0), np.max(trials, axis=0)], 5) if trials else 'missing')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    run(*(Path(p) for p in sys.argv[1:]))
