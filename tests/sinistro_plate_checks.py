"""Plant parity, shear, duplicates and false matches for the 2024 ON plate check."""
import numpy as np
from sinistro_plate import orient, solve, NoPlate, peaks, CENTER


def reject(a, b, xy):
    try:
        solve(a, b, xy)
    except NoPlate:
        return
    raise AssertionError("Inconclusive field was accepted")


def check():
    rng = np.random.default_rng(20240901)
    g = rng.uniform(-5, 1028, size=(225, 2))
    t = np.array([507., 588.])
    extra = rng.uniform(0, 1023, size=(240, 2))
    shear = np.array([[1.001, .002], [-.002, .999]])
    for p in range(8):
        def project(x):
            return orient(x-CENTER, p) @ shear + CENTER + [12.4, -26.9]
        exact = project(g)
        data = np.vstack([np.rint(exact[5:]), extra, project(t), np.rint(exact[10:20])])
        fitted, result = solve(g, data, t)
        assert result['parity'] == p and 145 <= result['matches'] <= 225
        assert np.linalg.norm(fitted(t)-project(t)) < .12
        assert np.max(np.linalg.norm(fitted(g)-exact, axis=1)) < .24
        assert result['nearest_to_target'] > 25
        assert result['matches'] == result['unique']
        # Replacing a point at the asteroid by a very close pair may not move the plate.
        b = np.vstack([data, project(t)+[2, 1], project(t)-[1, 2]])
        displaced, _ = solve(g, b, t)
        np.testing.assert_array_equal(displaced(g), fitted(g))
    reject(g, extra, t)
    reject(g, np.empty((0, 2)), t)
    reject(g, np.vstack([g+[30, -12], g-[30, -12]]), t)
    reject(g, np.vstack([g, 1023-g]), t)
    for step in (4, 5, 8, 11):
        reject(g, np.vstack([g, g+[step, 0]]), t)
    reject(g[:5], g[:5], t)
    # A perfect cluster near the target cannot support plate identification.
    central = g*.02 + t - 10
    reject(central, central, t)
    z = rng.normal(100., .4, (1024, 1024))
    z[511, 510] += 200
    z[10, 800] += 200
    seen = peaks(z)
    assert [510, 511] in seen.tolist() and [800, 10] in seen.tolist()
    print('8 signed orientations, displaced target, shear, ambiguous translations, wrong field and peak checks OK')


if __name__ == '__main__':
    check()
