"""BM-081. Test a symmetric undersampled profile on fixed training stamps only.

No WCS, external positions, transform residuals or control fields train this model.
See tracking/tucanae.md for the decision rule. No arguments runs planted controls.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

from dslr import sha
from tucanae_profiles import X, Y, comparable, fit, internal, measure, original

POWERS = [(i, n-i) for n in (0, 2, 4, 6) for i in range(n+1)]
BASE = np.zeros(len(POWERS))
BASE[0] = 1.
SCALE = np.sqrt(8*np.log(2))


def coords(p):
    x, y, width = p[..., :3].T
    return ((d.ravel() - c[..., None])*SCALE/width[..., None] for d, c in ((X,x), (Y,y)))


def basis(p):
    u, v = coords(p)
    g = np.exp(-.5*(u*u+v*v))
    return np.stack([g*u**i*v**j for i,j in POWERS], axis=-1)


def polynomial(coefficients):
    a = np.zeros((7, 7))
    for (i,j), value in zip(POWERS, coefficients, strict=True):
        a[i,j] = value
    return a


def model(p, a):
    u, v = coords(p)
    return p[4]+p[3]*np.polynomial.polynomial.polyval2d(u, v, a)*np.exp(-.5*(u*u+v*v))


def refine(z, previous, a):
    result = least_squares(lambda p: model(p, a)-z, previous, method='lm', max_nfev=40)
    x, y, width, amplitude, level = result.x
    valid = (result.success and 1 <= width <= 12 and x*x+y*y < 1.21 and amplitude > 0
             and np.sqrt(np.mean(result.fun**2)) <= .05*amplitude and (z-level).sum() > 0)
    if not valid:
        raise ValueError('rejected profile refinement')
    return result.x


def qualify(patch):
    # Keep the existing circular screen before assigning any row to either set.
    known = fit('gaussian', patch)
    if known is None:
        return None
    bg = np.median(patch[np.maximum(abs(X), abs(Y)) == 2])
    peak = patch[2,2]-bg
    z = ((patch-bg)/peak).ravel()
    p = refine(z, np.array([0., 0., 1.5, 1., 0.]), polynomial(BASE))
    np.testing.assert_allclose(p[:2], known[:2], atol=1e-5, rtol=0)
    return z, p, known[2]


def solve(stamps, params):
    # The check subset is never used in either side of the template fit.
    train = np.arange(len(stamps)) % 4 != 3
    assert np.isfinite(params).all() and np.all((params[:,2] >= 1) & (params[:,2] <= 12))
    shapes = []
    for _ in range(4):
        m = params[train]
        z = (stamps[train]-m[:,4,None])/m[:,3,None]
        design = basis(m).reshape(-1, len(POWERS))
        c, _, rank, _ = np.linalg.lstsq(design, z.ravel(), rcond=None)
        if rank != len(c) or c[0] <= 0 or not np.isfinite(c).all():
            raise ValueError('singular template')
        c /= c[0]
        shapes.append(c.tolist())
        a = polynomial(c)
        params = np.array([refine(patch, p, a) for patch,p in zip(stamps, params, strict=True)])
    return params, shapes


def disjoint(origins):
    train = np.arange(len(origins)) % 4 != 3
    gaps = cKDTree(origins[train]).query(origins[~train], p=np.inf)[0]
    return np.all(gaps > 4)


def sample(frame, xy):
    x, y = np.rint(xy).astype(int)
    patch = frame[y-1:y+2,x-1:x+2]
    j,i = np.unravel_index(patch.argmax(), patch.shape)
    x, y = x+i-1, y+j-1
    data = qualify(frame[y-2:y+3,x-2:x+3].astype(float))
    if data is not None:
        return np.array([x,y]), *data


def controls():
    assert not disjoint(np.array([[0,0],[1,40],[50,70],[4,4]]))
    assert disjoint(np.array([[0,0],[1,40],[50,70],[5,4]]))
    assert not internal(np.zeros((31, 4)), 1014)['pass_internal']
    assert not internal(np.zeros((80, 4)), 1014)['pass_internal']
    impulse = (X*X+Y*Y == 0).astype(float)
    assert qualify(impulse) is None
    phases = np.linspace(-.46, .46, 9)
    xy = np.array([(x,y) for x in phases for y in phases])
    # Explicit expressions for a circular core and a weak orthogonal distortion.
    for strength in [0., .02]:
        def truth(x, y):
            dx, dy = (X-x)*SCALE/1.45, (Y-y)*SCALE/1.45
            return np.exp(-.5*(dx**2+dy**2))*(1+strength*(dx**2-dy**2+.5*dx*dy))
        assert qualify(truth(0,0)+.7*truth(2,0)) is None
        records = [qualify(90+800*truth(x,y)) for x,y in xy]
        assert all(r is not None for r in records)
        stamps, params, _ = map(np.array, zip(*records))
        result, shapes = solve(stamps, params)
        error = np.linalg.norm(result[:,:2]-xy, axis=1)
        assert np.max(error) <= .02, error.max()
        # Replace all checks with the same distinct profile. A permutation
        # alone would leave any accidental sums over the check set unchanged.
        check = np.arange(len(stamps)) % 4 == 3
        alternate = qualify(65+500*truth(.12, -.18))
        stamps[check] = alternate[0]
        params[check] = alternate[1]
        changed, other = solve(stamps, params)
        assert shapes == other
        np.testing.assert_array_equal(result[~check], changed[~check])
        assert np.max(abs(result[check]-changed[check])) > .1
        print('81 phases', strength, 'maximum error', error.max(), flush=True)


def assess(points, images):
    pairs = []
    for row in points:
        a, b = [sample(image, xy) for image,xy in zip(images, row.reshape(2,2), strict=True)]
        # Reproduce the original detector, center, circular qualification
        # and flux on every row, including those later rejected as pairs.
        for image, xy, candidate in zip(images, row.reshape(2,2), (a,b), strict=True):
            prev = measure('gaussian', image, xy)
            assert (prev is None) == (candidate is None)
            if prev is not None:
                np.testing.assert_allclose(candidate[0]+candidate[2][:2], prev[:2], atol=1e-5, rtol=0)
                assert candidate[3] == prev[2]
        if a is not None and b is not None:
            pairs.append((a,b))
    ratios = np.array([b[3]/a[3] for a,b in pairs])
    mask = comparable(ratios) if len(ratios) else []
    kept = [pair for pair, ok in zip(pairs, mask, strict=True) if ok]
    meta = dict(profile_rejections=len(points)-len(pairs), contrast_rejections=len(pairs)-len(kept),
                retained=len(kept))
    if len(kept) < 32:
        return dict(**meta, pass_internal=False, reason='sparse')
    shapes, centers = [], []
    for frame in zip(*kept):
        origin, z, p, _ = map(np.array, zip(*frame))
        if not disjoint(origin):
            return dict(**meta, pass_internal=False, reason='shared training and check pixels')
        try:
            new, coeff = solve(z, p)
        except ValueError as exc:
            return dict(**meta, pass_internal=False, reason=str(exc))
        positions = new[:, :2]+origin
        if cKDTree(positions).query(positions, k=2)[0][:,1].min() <= 4:
            return dict(**meta, pass_internal=False, reason='close final detections')
        shapes.append(coeff[-1])
        centers.append(positions)
    return dict(**meta, **internal(np.column_stack(centers), 1014), templates=shapes)


def screen(cli, work, destination):
    lock = json.loads((Path(__file__).parents[1]/'tracking/tucanae-profiles.json').read_bytes())
    assert sha(cli) == lock['cli']
    cases = []
    for i, known in enumerate(lock['cases'], 1):
        points, images, digests = original(cli, work, i)
        assert digests == known['inputs'] and known['case'] == i
        result = assess(points, images)
        assert result['retained'] == known['gaussian']['matched']
        for field in ('profile_rejections', 'contrast_rejections'):
            assert result[field] == known['gaussian'][field]
        print(i, {k:v for k,v in result.items() if k != 'templates'}, flush=True)
        cases.append(dict(case=i, inputs=digests, result=result))
    assert len(cases) == 4
    with destination.open('x') as out:
        json.dump(dict(cli=sha(cli), cases=cases), out, indent=2, allow_nan=False)
        out.write('\n')
    assert all(r['result']['pass_internal'] for r in cases), 'development screen failed'


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('paths', nargs='*', type=Path)
    opt = arg.parse_args()
    if len(opt.paths) not in (0,3):
        arg.error('Use a CLI, the prepared development directory and a new report path')
    controls()
    if opt.paths:
        screen(*opt.paths)
