"""Synthetic tests of the independent reference, with no user input."""
import numpy as np
from scipy.ndimage import gaussian_filter

from flip import highpass, match, measure


def artificial(shape):
    rng = np.random.default_rng(2781)
    image = rng.normal(1000, 3, shape)
    stars = np.zeros(shape)
    h, w = shape
    for _ in range(90):
        x, y = rng.integers([20, 20], [w-20, h-20])
        stars[y, x] = rng.uniform(9000, 50000)
    return image + gaussian_filter(stars, 2.8)


def check():
    for shape in ((654, 1057), (267, 451), (1288, 1688), (380, 602)):
        image = artificial(shape)
        fixed = highpass(image)
        assert np.isclose(np.linalg.norm(fixed), 1)
        for flipped in (False, True):
            target = np.roll(image, (8, -14), axis=(0, 1))
            if flipped:
                target = target[::-1, ::-1]
            score, delta = match(highpass(target), fixed)
            other, shift = match(highpass(target[::-1, ::-1]), fixed)
            winner, offset = (other, shift) if flipped else (score, delta)
            assert winner > 0.9 and abs(score-other) > 0.15
            assert np.array_equal(offset, [-14, 8])
        assert measure(image, shape[1]-1, 25) is None
        assert measure(image, 15, shape[0]-1) is None
    # Centroid conventions, including a large image beyond the old bounds.
    y, x = np.indices((1410, 1800))
    image = 800 + 9000*np.exp(-((x-1775.3)**2 + (y-1322.7)**2)/14)
    assert np.allclose(measure(image, 1775, 1323), [1775.3, 1322.7], atol=1e-4, rtol=0)
    image[1322, 1775] = 65535
    assert measure(image, 1775, 1323) is None
    blank = highpass(np.zeros((125, 185)))
    assert np.isfinite(blank).all() and match(blank, blank)[0] == 0
    symmetric = artificial((240, 450))
    symmetric += symmetric[::-1, ::-1].copy()
    a, b = highpass(symmetric), highpass(symmetric[::-1, ::-1])
    assert abs(match(a, a)[0]-match(b, a)[0]) < 0.15
    print('Independent reference passed 4 detector shapes, both orientations, saturation, edges, blank and ambiguous fields')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    check()
