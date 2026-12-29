"""BM-081 reference screen using only existing matched source stamps.

Do not fit to external stars. The screening step never reads their files.
Run the original independent tests on any production candidate separately.
"""
import argparse
import csv
import json
from pathlib import Path
import subprocess

from astropy.io import fits
import numpy as np
from scipy.optimize import least_squares

from dslr import sha
from field import design
from tucanae import manifest

Y, X = np.mgrid[-2:3, -2:3]
BETA = 2.5


def quadrature(n):
    x, w = np.polynomial.legendre.leggauss(n)
    u, v = np.meshgrid(x*.5, x*.5)
    return u.ravel(), v.ravel(), np.outer(w*.5, w*.5).ravel()


QUAD = quadrature(3)


def profile(kind, x, y, fwhm, quad=QUAD):
    dx, dy = X - x, Y - y
    if kind == 'gaussian':
        return np.exp(-4*np.log(2)*(dx*dx + dy*dy)/fwhm**2)
    assert kind == 'moffat'
    u, v, weights = quad
    radius = (dx[:, :, None]+u)**2+(dy[:, :, None]+v)**2
    k = 4*(2**(1/BETA)-1) / fwhm**2
    kernel = (1 + k*radius)**(-BETA)
    # Normalize by the peak when the source lands at the pixel center.
    return (kernel @ weights) / ((1+k*(u*u+v*v))**(-BETA) @ weights)


def fit(kind, patch):
    if patch.shape != (5, 5) or not np.isfinite(patch).all():
        return None
    bg = np.median(patch[np.maximum(abs(X), abs(Y)) == 2])
    peak = patch[2, 2]-bg
    if peak <= 0 or np.count_nonzero(patch >= patch[2, 2]) != 1:
        return None
    z = (patch-bg)/peak

    def residual(p):
        return (p[3]*profile(kind, *p[:3]) + p[4] - z).ravel()

    model = least_squares(residual, [0., 0., 1.5, 1., 0.], method='lm', max_nfev=40)
    x, y, width, amplitude, level = model.x
    if not model.success or amplitude <= 0 or not 1 <= width <= 12 or x*x+y*y >= 1.21:
        return None
    if np.sqrt(np.mean(model.fun**2)) > .05*amplitude:
        return None
    flux = peak*(z-level).sum()
    if flux <= 0 or not np.isfinite(flux):
        return None
    return np.array([x, y, flux])


def measure(kind, frame, point):
    # Recover the strict local maximum used by the detector even when its
    # subpixel centroid lies across a pixel boundary.
    x, y = np.rint(point).astype(int)
    patch = frame[y-1:y+2, x-1:x+2]
    j, i = np.unravel_index(patch.argmax(), patch.shape)
    x += i-1
    y += j-1
    result = fit(kind, frame[y-2:y+3, x-2:x+3].astype(float))
    if result is None:
        return None
    return result + [x, y, 0.]


def comparable(ratios):
    center = np.median(ratios)
    return (ratios >= .5*center) & (ratios <= 2*center)


def internal(points, side):
    if len(points) < 32:
        return dict(pass_internal=False, reason='sparse', matched=len(points))
    train = np.arange(len(points)) % 4 != 3
    c, d = points[:, :2]/side, points[:, 2:4]
    cells = np.floor(c[train]*4).astype(int)
    count = len(np.unique(cells, axis=0))
    spread = np.ptp(c[train], axis=0)
    if count < 6 or min(spread) < .45:
        return dict(pass_internal=False, reason='concentrated', matched=len(points))
    a = design(c)

    def errors(n):
        coefs = np.linalg.lstsq(a[train, :n], d[train], rcond=None)[0]
        return np.linalg.norm(d - a[:, :n] @ coefs, axis=1)

    def rms(e):
        return float(np.sqrt(np.mean(e**2)))
    base, curve = errors(3), errors(6)
    affine, check = rms(base[~train]), rms(curve[~train])
    fitted = rms(curve[train])
    return dict(matched=len(c), fit=fitted, affine=affine, check=check, worst=float(curve.max()),
                pass_internal=bool(check < .95*affine and check+.001 < affine and
                                   max(fitted, check) <= .5 and curve.max() <= 1.5))


def controls():
    q = quadrature(11)
    assert not internal(np.zeros((31, 4)), 1014)['pass_internal']
    assert not internal(np.zeros((55, 4)), 1014)['pass_internal']
    np.testing.assert_array_equal(comparable(np.array([1., 1., 2., .4, 2.1])), [1, 1, 1, 0, 0])
    for kind in ('gaussian', 'moffat'):
        err = []
        for x in np.linspace(-.48, .48, 9):
            for y in np.linspace(-.48, .48, 9):
                patch = 100 + 3000*profile(kind, x, y, 1.45, q)
                result = fit(kind, patch)
                assert result is not None
                err.append(np.linalg.norm(result[:2]-[x,y]))
        assert max(err) < .02, (kind, max(err))
        assert fit(kind, (X*X+Y*Y == 0).astype(float)) is None
        blend = profile(kind, 0, 0, 1.45, q)+.7*profile(kind, 2, 0, 1.45, q)
        assert fit(kind, blend) is None
        print(kind, '81 phases max', max(err), 'impulse and blend rejected', flush=True)


def original(cli, work, case):
    files = [work / str(case) / name / 'input.fit' for name in manifest('development')[1][case-1][:2]]
    result = subprocess.run([cli, 'registration', 'star-pairs', *files], capture_output=True,
                            timeout=30, check=True, text=True)
    records = list(csv.DictReader(result.stdout.splitlines()))
    points = np.array([[float(r[key]) for key in ('x', 'y', 'u', 'v')] for r in records])
    assert np.array_equal([r['role']=='fit' for r in records], np.arange(len(points))%4 != 3)
    images = [fits.getdata(path, memmap=True) for path in files]
    assert all(image.shape == (1014,1014) for image in images)
    return points, images, list(map(sha, files))


def assess(kind, points, images):
    pairs = []
    for p in points:
        a = measure(kind, images[0], p[:2])
        b = measure(kind, images[1], p[2:])
        if a is not None and b is not None:
            pairs.append([*a[:2], *b[:2], b[2]/a[2]])
    records = np.array(pairs).reshape(-1,5)
    valid = comparable(records[:,4]) if pairs else np.array([], dtype=bool)
    result = internal(records[valid, :4], 1014)
    result['profile_rejections'] = len(points)-len(records)
    result['contrast_rejections'] = int((~valid).sum())
    return result


def screen(cli, work, destination):
    cases = []
    for k in range(1, 5):
        points, images, digests = original(cli, work, k)
        row = dict(case=k, inputs=digests, original=internal(points, 1014))
        for kind in ('gaussian', 'moffat'):
            row[kind] = assess(kind, points, images)
            print(k, kind, row[kind], flush=True)
        cases.append(row)
    eligible = [kind for kind in ('gaussian', 'moffat') if all(r[kind]['pass_internal'] for r in cases)]
    with destination.open('x') as out:
        json.dump(dict(cli=sha(cli), cases=cases, eligible=eligible), out, indent=2, allow_nan=False)
        out.write('\n')
    assert eligible, 'Neither method cleared all development checks'


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('paths', nargs='*', type=Path)
    opt = arg.parse_args()
    controls()
    if opt.paths:
        if len(opt.paths) != 3:
            arg.error('Use a CLI, the prepared development directory and a new report path')
        screen(*opt.paths)
