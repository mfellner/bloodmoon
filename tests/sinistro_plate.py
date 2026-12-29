"""Identify the orientation of a Sinistro window using faint Gaia guides only.

Offline reference measurement for the fixed 2024 ON cameras. A nominal WCS,
field, epoch and plate scale are required. This is not a blind solver.
"""
from functools import partial

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

CENTER = 511.5
RADIUS = 150


class NoPlate(ValueError):
    """The guide field does not unambiguously constrain a map."""


def peaks(image):
    if image.shape not in ((1024, 1024), (1022, 1024)) or not np.isfinite(image).all():
        raise NoPlate('geometry or finite samples')
    z = ndimage.gaussian_filter(image.astype('f4'), .9)
    maxima = z == ndimage.maximum_filter(z, size=5)
    found = []
    half = image.shape[0]//2
    for x, y in [(0, 0), (512, 0), (512, half), (0, half)]:
        tile = np.s_[y:y+half, x:x+512]
        v = z[tile]
        m = np.median(v)
        d = 1.4826*np.median(abs(v-m))
        if not d > 0:
            continue
        yy, xx = np.where(maxima[tile] & (v >= m+5*d))
        found.append(np.column_stack((xx+x, yy+y)))
    if not found:
        raise NoPlate('no peaks')
    return np.vstack(found)


def orient(x, parity):
    if parity >= 4:
        x = x[..., ::-1]
    return x * [1-2*(parity % 2), 1-2*((parity//2) % 2)]


def norm(v):
    return np.linalg.norm(v, axis=-1)


def initial(guides, candidates, target):
    # Exclude the full possible target region for all eight orientations.
    outside = norm(candidates-CENTER) > norm(target-CENTER)+RADIUS+35
    points = candidates[outside]
    if min(len(points), len(guides)) < 24:
        raise NoPlate('too few exterior guides')
    tree = cKDTree(points)
    alternatives = []
    for p in range(8):
        test = orient(guides-CENTER, p)+CENTER
        pairs = cKDTree(test).sparse_distance_matrix(tree, RADIUS, output_type='coo_matrix')
        delta = points[pairs.col]-test[pairs.row]
        hist = np.histogram2d(*delta.T, bins=2*RADIUS+1, range=[[-RADIUS-.5, RADIUS+.5]]*2)[0]
        score = ndimage.gaussian_filter(hist, 1.3, mode='constant')
        local = (score == ndimage.maximum_filter(score, size=3, mode='constant')) & (score > 0)
        for i, j in np.argwhere(local):
            alternatives.append((float(score[i, j]), p, [int(i)-RADIUS, int(j)-RADIUS]))
    alternatives.sort(reverse=True)
    if not alternatives or alternatives[0][0] < 2.5:
        raise NoPlate('weak initial match')
    return alternatives


def map_points(x, matrix):
    return (np.asarray(x)-CENTER) @ matrix[:2]+matrix[2]+CENTER


def refine(guides, points, target, p, shift):
    matrix = np.vstack((orient(np.eye(2), p), shift))
    for radius in (6., 3., 2., 1.5):
        approximate = map_points(target, matrix)
        good = points[norm(points-approximate) > 35]
        expect = map_points(guides, matrix)
        if len(good) < 24:
            raise NoPlate('no guide support outside target')
        ds, ix = cKDTree(good).query(expect, k=2)
        back, other = cKDTree(expect).query(good, k=2)
        dist, index = ds[:, 0], ix[:, 0]
        exact = (dist < ds[:, 1]) & (back[index, 0] < back[index, 1])
        use = exact & (dist < radius) & (other[index, 0] == np.arange(len(guides)))
        match = good[index[use]]
        if len(match) < 24:
            raise NoPlate('too few mutual guide pairs')
        design = np.column_stack((guides[use]-CENTER, np.ones(len(match))))
        matrix, _, rank, _ = np.linalg.lstsq(design, match-CENTER, rcond=None)
        change = norm(map_points(target, matrix)-approximate)
        sv = np.linalg.svd(matrix[:2], compute_uv=False)
        geometry = np.linalg.cond(design / [CENTER, CENTER, 1.])
        if rank != 3 or geometry > 100 or change > radius or np.max(abs(sv-1)) > .02:
            raise NoPlate('unstable scale or shift')
    model = partial(map_points, matrix=matrix)
    err = norm(model(guides[use])-match)
    nearest = float(np.min(norm(match-model(target))))
    unique = len(np.unique(match, axis=0))
    if unique != len(match) or not nearest > 25:
        raise NoPlate('non-unique or contaminated guides')
    return model, dict(parity=p, shift=shift, matches=len(match), unique=unique, detected=len(points),
                       nearest_to_target=nearest, matrix=matrix.tolist(), rms=float(np.mean(err**2)**.5))


def solve(guides, detections, target):
    """Treat close votes as one solution only when their fitted maps agree."""
    points = np.unique(detections, axis=0)
    votes = initial(guides, points, target)
    strongest, p, shift = votes[0]
    model, report = refine(guides, points, target, p, shift)
    report.update(peak=strongest, runner_up=0., consistent=1)
    # A rotated field can generate several nearby translation maxima. Never
    # suppress by shift alone. Independently fit every comparable contender.
    corners = np.array([[0, 0], [0, 1023], [1023, 0], [1023, 1023]])
    for score, q, offset in votes[1:]:
        if strongest >= 1.6*score:
            report['runner_up'] = score
            break
        trial, _ = refine(guides, points, target, q, offset)
        if q != p or np.max(norm(trial(corners)-model(corners))) > .1:
            raise NoPlate('ambiguous translation or parity')
        report['consistent'] += 1
    return model, report


class Corrected:
    def __init__(self, base, transform):
        self.base, self.transform = base, transform
        self.scale = np.sqrt(abs(np.linalg.det(base.pixel_scale_matrix)))*3600
        if not abs(self.scale-.778) < .001:
            raise NoPlate('unexpected window scale')

    def all_world2pix(self, ra, dec, origin):
        assert origin == 0
        return self.transform(np.array(self.base.all_world2pix(ra, dec, 0)).T).T
