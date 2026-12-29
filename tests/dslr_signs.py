"""Locate signed values on a common storage grid without refitting a field."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from astropy.io import fits
from dslr import sha
from dslr_registration import read_report
from flip_siril import write


def canonical(a, order):
    if order == 'BOTTOM-UP':
        return a[:, ::-1, :]
    if order == 'TOP-DOWN':
        return a
    raise ValueError('Unknown storage order')


def support(transforms, x, y, width, height):
    a, b, dx, dy = transforms.T
    i, j = a*x - b*y + dx, b*x + a*y + dy
    return int(np.count_nonzero((i >= 0) & (i <= width-1) & (j >= 0) & (j <= height-1)))


def scan(blood, siril, transforms):
    assert blood.shape == siril.shape
    channels, h, w = blood.shape
    assert channels == 3
    sites = []
    for c, name in enumerate('RGB'):
        for at in range(0, h, 128):
            a = blood[c, at:at+128]
            b = siril[c, at:at+128]
            assert np.isfinite(a).all() and np.isfinite(b).all()
            for row, col in np.argwhere((a <= 0) | (b <= 0)):
                x, y = int(col), at+int(row)
                sites.append(dict(channel=name, x=x, y=y, blood=float(a[row,col]), siril=float(b[row,col]),
                                  blood_coverage=support(transforms, x, y, w, h)))
    return sites


def control():
    a = np.ones((3, 5, 6), dtype='f4')
    b = a.copy()
    a[2, 0, 0] = -4
    b[2, 4, 0] = 0
    b[1, 0, 0] = -2
    models = np.array([[1, 0, 0, 0], [1, 0, 0, -1], [1, 0, .5, .5], [0, -1, 0, 5]])
    points = scan(canonical(a, 'TOP-DOWN'), canonical(b, 'BOTTOM-UP'), models)
    assert points == [dict(channel='G', x=0, y=4, blood=1., siril=-2., blood_coverage=2),
                      dict(channel='B', x=0, y=0, blood=-4., siril=0., blood_coverage=2)]
    try:
        canonical(a, 'UNKNOWN')
    except ValueError:
        pass
    else:
        raise AssertionError('Ambiguous orientation accepted')
    print('Signed, disjoint, opposite-row and detector-coverage controls passed')


def audit(root, destination):
    transforms = read_report(root/'geometry/registration.csv', 44)
    images, info = {}, {}
    for name in ('blood', 'siril'):
        folder = root/'pairs/warm'/name
        record = json.loads((folder/'result.json').read_text())
        master = folder/'average.fit'
        assert sha(master) == record['sha256']
        a, h = fits.getdata(master, header=True, memmap=True)
        assert h['BITPIX'] == -32 and h['ROWORDER'] == record['order']
        assert a.shape == (3, 3744, 5616)
        assert hashlib.sha256(memoryview(a)).hexdigest() == record['pixels']
        images[name] = canonical(a, record['order'])
        info[name] = {k: record[k] for k in ('sha256', 'pixels', 'negatives', 'zeros', 'order')}
    sites = scan(images['blood'], images['siril'], transforms)
    for name in images:
        assert sum(r[name] < 0 for r in sites) == info[name]['negatives']
        assert sum(r[name] == 0 for r in sites) == info[name]['zeros']
    assert all(1 <= row['blood_coverage'] <= 44 for row in sites)
    coincidences = sum(r['blood'] < 0 and r['siril'] == 0 for r in sites)
    print('Blood negatives at Siril zeros', coincidences, 'of', len(sites), 'union sites')
    write(destination, dict(inputs=info, sites=sites, coincidences=coincidences))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('paths', nargs='*', type=Path)
    opt = arg.parse_args()
    control()
    if opt.paths:
        if len(opt.paths) != 2:
            arg.error('Use the paired lab directory and an unused report path')
        audit(*opt.paths)
