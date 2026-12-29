"""Known geometry with no common bright pairs, plus rejection and replay."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from astropy.io import fits


W, H = 720, 496


def sample(rng, n, seeds=()):
    points = list(seeds)
    while len(points) < n + len(seeds):
        p = rng.uniform([54, 54], [W-54, H-54])
        if all(np.linalg.norm(q-p) > 31 for q in points):
            points.append(p)
    return np.array(points[len(seeds):])


def image(path, points, limits):
    frame = np.full((H, W), -6., dtype='f8')
    for (x, y), signal in zip(points, limits, strict=True):
        i, j = round(x), round(y)
        ygrid, xgrid = np.mgrid[j-12:j+13, i-12:i+13]
        frame[j-12:j+13, i-12:i+13] += signal * np.exp(-((xgrid-x)**2+(ygrid-y)**2)/9)
    fits.writeto(path, frame.astype('f4'))
    return path


def model(xy, a, b, dx, dy):
    return xy @ np.array([[a, b], [-b, a]]) + [dx, dy]


def run(cli, root, *args, ok=True):
    p = subprocess.run([cli, *args], cwd=root, capture_output=True, timeout=60)
    assert p.returncode == (0 if ok else 1), (args[0], p.stderr[:240])
    return p.stdout if ok else p.stderr


def report(cli, root, paths, name):
    buf = run(cli, root, 'registration', 'similarity', *paths)
    (root/(name+'.csv')).write_bytes(buf)
    rows = list(csv.DictReader(buf.decode().splitlines()))
    assert len(rows) == len(paths) and rows[0]['status'] == 'reference'
    return rows


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(cli, root, prior):
    rng = np.random.default_rng(625021)
    stars = sample(rng, 24)
    truths = [(1., 0., 0., 0.), (1., 0., 8., -3.),
              (-1., 0., W-1, H-1), (1.005, .012, -5.25, 4.12)]
    paths = []
    for i, t in enumerate(truths):
        moving = model(stars, *t)
        points = np.vstack([sample(rng, 13, moving), moving])
        signal = np.r_[np.arange(13)*19.+500., np.arange(24)*5.+108.]
        paths.append(image(root/f'light{i}.fit', points, signal))
    grid = np.mgrid[0:6, 0:6].reshape(2, -1).T * [86, 64] + [120, 67]
    wrong = image(root/'other.fit', sample(rng, 37), np.arange(37)*9.+210.)
    repeated = image(root/'repeat.fit', grid, np.arange(36)+400.)
    broken = root/'bad.fit'
    broken.write_bytes(b'Not an image')
    originals = {p:sha(p) for p in [*paths, wrong, repeated, broken]}
    if prior:
        old = report(prior, root, paths, 'before')
        assert any(r['status']=='unmatched' for r in old), old
        # The old checkpoint must not silently mix two alignment algorithms.
        cp = root/'old.bmresume'
        okay = [paths[0], paths[0]]
        run(prior, root, 'resume', 'mean', cp, root/'previous.fit', '--similarity', *okay)
        digest = sha(cp)
        old_dest = root/'stale.fit'
        run(cli, root, 'resume', 'mean', cp, old_dest, '--similarity', *okay, ok=False)
        assert not old_dest.exists() and sha(cp) == digest
        print('Old modes', [r['status'] for r in old], 'old checkpoint refused')
    rows = report(cli, root, paths, 'current')
    probes = np.array([[0, 0], [W-1, 0], [0, H-1], [W-1, H-1], [W/2, H/2]])
    for row, t in zip(rows[1:], truths[1:], strict=True):
        assert row['status']=='matched' and int(row['matched']) >= 22, row
        fit = [float(row[k]) for k in ('a', 'b', 'dx_px', 'dy_px')]
        error = np.linalg.norm(model(probes, *t)-model(probes, *fit), axis=1)
        print(row['light'], row['matched'], 'max corner or center error', error.max())
        assert error.max() < .1 and float(row['rms_px']) <= .5
    for name, pair in [('unrelated', [paths[0],wrong]), ('symmetric',[repeated,repeated])]:
        r = report(cli, root, pair, name)
        assert r[1]['status']=='unmatched', r
        dest = root/(name+'.fit')
        run(cli, root, 'stack', 'mean', dest, '--similarity', *pair, ok=False)
        assert not dest.exists()
    output = root/'mean.fit'
    run(cli, root, 'stack', 'mean', output, '--similarity', paths[0], broken, ok=False)
    assert not output.exists()
    run(cli, root, 'stack', 'mean', output, '--similarity', *paths)
    digest = sha(output)
    assert (fits.getdata(output) < 0).any()
    run(cli, root, 'stack', 'mean', output, '--similarity', *paths, ok=False)
    assert sha(output) == digest
    cp = root/'test.bmresume'
    for k in range(2):
        save = root/f'replay{k}.fit'
        run(cli, root, 'resume', 'mean', cp, save, '--similarity', *paths)
        assert sha(save) == digest
    run(cli, root, 'info', output)
    assert {p:sha(p) for p in originals} == originals
    print('Blank destination on failure, retry, collision, checkpoints and reopen', digest)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli', type=Path)
    arg.add_argument('--keep', type=Path)
    arg.add_argument('--prior', type=Path)
    a = arg.parse_args()
    prior = a.prior.resolve() if a.prior else None
    if a.keep:
        a.keep.mkdir()
        check(a.cli.resolve(), a.keep.resolve(), prior)
    else:
        with tempfile.TemporaryDirectory() as d:
            check(a.cli.resolve(), Path(d), prior)
