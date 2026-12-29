"""One fixed orientation check for 2024 MK, independent of both applications."""
from functools import partial
import sys

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

import sinistro_plate_checks
import sinistro_positions
from sinistro_plate import CENTER, RADIUS, NoPlate, map_points, norm, orient, refine


def rotate(angle):
    theta = np.deg2rad(angle)
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[c, s], [-s, c]])


def candidates(guides, points, target):
    exterior = points[norm(points-CENTER) > norm(target-CENTER)+RADIUS+35]
    if min(len(exterior), len(guides)) < 24:
        raise NoPlate('too few exterior guides')
    tree = cKDTree(exterior)
    votes = []
    for step in range(-16, 17):
        angle = step/8
        rotated = (guides-CENTER) @ rotate(angle)
        for p in range(8):
            test = orient(rotated, p)+CENTER
            pairs = cKDTree(test).sparse_distance_matrix(tree, RADIUS, output_type='coo_matrix')
            delta = exterior[pairs.col]-test[pairs.row]
            hist = np.histogram2d(*delta.T, bins=2*RADIUS+1, range=[[-RADIUS-.5, RADIUS+.5]]*2)[0]
            score = ndimage.gaussian_filter(hist, 1.3, mode='constant')
            # Only discard votes that cannot compete even with the
            # minimum allowed score. Include maxima below 2.5.
            if score.max()*1.6 < 2.5:
                continue
            local = (score == ndimage.maximum_filter(score, size=3, mode='constant')) & (score*1.6 >= 2.5)
            for i, j in np.argwhere(local):
                votes.append((float(score[i, j]), angle, p, [int(i)-RADIUS, int(j)-RADIUS]))
    votes.sort(reverse=True)
    if not votes or votes[0][0] < 2.5:
        raise NoPlate('weak initial match')
    return votes


def solve(guides, detections, target):
    points = np.unique(detections, axis=0)
    votes = candidates(guides, points, target)
    peak, _, parity, _ = votes[0]
    corners = np.array([[0, 0], [0, 1023], [1023, 0], [1023, 1023]])
    report = model = None
    for score, angle, p, shift in votes:
        if peak >= 1.6*score:
            report['runner_up'] = score
            break
        rotation = rotate(angle)
        _, fit = refine((guides-CENTER) @ rotation+CENTER, points,
                        (target-CENTER) @ rotation+CENTER, p, shift)
        matrix = np.asarray(fit['matrix'])
        matrix[:2] = rotation @ matrix[:2]
        trial = partial(map_points, matrix=matrix)
        if model is None:
            model, report = trial, fit
            report.update(peak=peak, runner_up=0., consistent=1, seed_angle=angle, matrix=matrix.tolist())
        elif parity != p or np.max(norm(trial(corners)-model(corners))) > .1:
            raise NoPlate('ambiguous translation, rotation or parity')
        else:
            report['consistent'] += 1
    return model, report


def planted(solver):
    rng = np.random.default_rng(3581576)
    g = rng.uniform(0, 1023, size=(165, 2))
    t = np.array([498., 552.])
    extra = rng.uniform(0, 1023, size=(770, 2))
    for angle, p in ((-2., 1), (-1.4375, 5), (1.1875, 0), (2., 7)):
        def project(x):
            return orient((x-CENTER) @ rotate(angle), p) + CENTER + [12., -26.]
        exact = project(g)
        points = np.vstack([np.rint(exact[5:]), extra, project(t)])
        fitted, result = solver(g, points, t)
        assert result['parity'] == p and result['matches'] >= 145
        assert np.max(norm(fitted(g)-exact)) < .24 and norm(fitted(t)-project(t)) < .12
        assert result['peak'] >= 2.5
        print('angle', angle, result['matches'], 'matches, peak', round(result['peak'], 3))
    # A second solution at another angle must not be hidden by choosing
    # only the best orientation or translation in each field.
    other = (g-CENTER) @ rotate(1.5) + CENTER + [18., -11.]
    try:
        solver(g, np.vstack([g, other]), t)
    except NoPlate:
        return
    raise AssertionError('Accepted two incompatible rotated fields')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    if sys.argv[1:] == ['--controls']:
        planted(solve)
        sinistro_plate_checks.solve = solve
        sinistro_plate_checks.check()
    else:
        if '--split' not in sys.argv or sys.argv[sys.argv.index('--split')+1] != 'mk':
            raise SystemExit('Supplement only for the MK exposures')
        # Substitute only the initial orientation search in this process.
        # The locked astrometry, detector, cuts and upstream scripts stay intact.
        sinistro_positions.solve = solve
        sinistro_positions.main()
