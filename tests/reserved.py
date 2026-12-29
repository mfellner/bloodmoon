"""Independent raw registration and manual master checks on reserved nights.

See tracking/holomon.md for the two public archives and predeclared gates.
Keep reports and temporary copies out of the checkout. No network access.
"""
import argparse
import collections
import csv
from datetime import datetime, timedelta
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import time

from astropy.io import fits
import numpy as np
from scipy.spatial import cKDTree

from flip import detections, guides, highpass, match, measure


# Canonical header inventory hashes include SHA-256 for each complete FITS.
NIGHTS = {
    'tres1': ('f65afd3f8eab5793f99cff580d8c80733d39da0a9f8af9f7194b3bd90de14df8', 112, '2016-07-10'),
    'hat4000': ('5972d639081e22f220570baac1a59895b2d74ddfebae3701d4a6791c3cbac405', 368, '2017-10-05'),
    'hat11000': ('2e8e6d85e7f4243eac112aecd2a2fcbed922709ef373da80fd4c01f1e9297079', 311, '2017-10-05'),
    'wasp11': ('d8ca55bff434e1083fc8ef3d898273f8c593d08e842457ec67d42459f189244d', 313, '2017-10-08'),
    'nunki36': ('fd469e05799bf8289ac0e59cf1e84f4e7bf5fa53135316b6a25941b7fe0fc708', 193, '2018-04-21')
}


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def inventory(name, root, out):
    expected, count, date = NIGHTS[name]
    rows = []
    for path in root.iterdir():
        if path.name.startswith('.') or path.suffix.lower() not in ('.fts', '.fit', '.fits'):
            continue
        assert path.is_file() and not path.is_symlink()
        h = fits.getheader(path)
        stamp = h['DATE-OBS']
        if len(stamp) == 10:
            stamp += 'T' + h['TIME-OBS']
        when = datetime.fromisoformat(stamp.rstrip('Z'))
        day = (when-timedelta(hours=12)).date().isoformat()
        rows.append([path.name, digest(path), h.get('IMAGETYP', h.get('FRAME')), stamp,
                     day, h.get('EXPTIME', h.get('EXPOSURE'))])
    rows.sort(key=lambda row: row[3])
    assert len({row[3] for row in rows}) == len(rows)
    table = out/'inventory.json'
    with table.open('x') as f:
        print('[', file=f)
        print(',\n'.join('  '+json.dumps(row, separators=(',', ':')) for row in rows), file=f)
        print(']', file=f)
    assert digest(table) == expected, 'Unexpected source files or order'
    files = collections.defaultdict(list)
    for filename, _, kind, _, day, length in rows:
        role = kind[0]
        if role == 'L':
            assert day == date and length == (120 if name == 'tres1' else 60)
        files[role].append(root/filename)
    assert len(files['L']) == count
    print(name, 'verified inventory', len(rows), 'lights', count, 'night', date)
    return files


def read(path):
    return fits.getdata(path).astype('f4')


def calibrate(cli, name, files, out):
    inputs = files['L']
    lights = [inputs[0], inputs[len(inputs)//2], inputs[-1]]
    flats = files['F']
    options = {'tres1': [6.], 'wasp11': [3.5, 5.], 'hat4000': [14.], 'hat11000': [17.], 'nunki36': [None]}[name]
    failures = []
    for duration in options:
        trial = [p for p in flats if duration is None or fits.getheader(p)['EXPTIME'] == duration]
        assert len(trial) == (11 if name == 'tres1' else 5 if duration else 1)
        paths = lights + files['B'] + files['D'] + trial
        roles = 'LLL' + 'B'*len(files['B']) + 'D'*len(files['D']) + 'F'*len(trial)
        flag = '--masters=median:median:median'
        forbidden = out/f'refuse-{duration}.fit'
        test = subprocess.run([cli, 'calibrate', roles, 'mean', forbidden, flag+':night', *paths],
                              capture_output=True, timeout=150)
        (out/f'refuse-{duration}.log').write_bytes(test.stdout + test.stderr)
        print('Strict comparison', duration, 'exit', test.returncode, 'wrote', forbidden.exists())
        if test.returncode <= 0 or forbidden.exists():
            failures.append('strict grouping did not refuse '+str(duration))
        if duration is None:
            continue
        if name == 'hat11000':
            # Calibration files share the final window, not the first 183 lights.
            reject = out/'wrong-origin.fit'
            manual = subprocess.run([cli, 'calibrate', roles, 'mean', reject, flag, *paths],
                                    capture_output=True, timeout=150)
            (out/'wrong-origin.log').write_bytes(manual.stdout+manual.stderr)
            print('Detector mismatch', 'exit', manual.returncode, 'wrote', reject.exists())
            if manual.returncode <= 0 or reject.exists():
                failures.append('wrong detector window accepted')
            continue
        dest = out/f'manual-{duration}.fit'
        subprocess.run([cli, 'calibrate', roles, 'mean', dest, flag, *paths],
                       capture_output=True, timeout=150, check=True)

        def median(group):
            return np.median(np.stack([read(p) for p in group]), axis=0)

        dark = median(files['D'])
        flat = median(trial)-median(files['B'])
        assert flat.min() > 0
        scale = (flat.astype('f8')/flat.mean(dtype='f8')).astype('f4')
        mean = np.mean([(read(p)-dark)/scale for p in lights], axis=0, dtype='f8').astype('f4')
        result = fits.getdata(dest)
        assert result.shape == mean.shape and result.dtype.kind == 'f' and result.itemsize == 4
        valid = (np.isfinite(result) & np.isfinite(mean)
                 & (result >= np.nextafter(mean, np.float32(-np.inf)))
                 & (result <= np.nextafter(mean, np.float32(np.inf))))
        print('Manual flats', duration, 's pixels', mean.size, 'different', np.count_nonzero(result != mean),
              'outside one step', np.count_nonzero(~valid), 'max absolute', np.max(np.abs(mean-result)))
        if not valid.all():
            failures.append('manual calibration '+str(duration))
    return failures


def report(cli, mode, paths, output=None):
    data = subprocess.run([cli, 'registration', mode, *paths], check=True,
                          capture_output=True, timeout=600).stdout
    if output is not None:
        with output.open('xb') as f:
            f.write(data)
    rows = list(csv.DictReader(io.StringIO(data.decode())))
    assert [int(r['light']) for r in rows] == list(range(1, len(paths)+1))
    assert rows[0]['status'] == 'reference'
    return rows


def stars(image):
    return detections(image, np.empty((0, 2)))


def withheld(image):
    coords = stars(image)
    distances = cKDTree(coords).query(coords, k=2)[0][:, 1]
    measured = []
    for pos, dist in zip(coords, distances):
        if dist >= 25:
            point = measure(image, *pos)
            if point is not None:
                measured.append(point)
    return np.array(measured[::3]).reshape(-1, 2)


def orientation(image, fixed):
    direct, delta = match(highpass(image), fixed)
    reverse, opposite = match(highpass(image[::-1, ::-1]), fixed)
    valid = max(direct, reverse) >= 0.25 and abs(direct-reverse) >= 0.15
    return direct, reverse, valid, (opposite if reverse > direct else delta)


def positions(image, hidden, turned, delta):
    prediction = hidden + delta
    if turned:
        prediction = np.array(image.shape[::-1])-1-prediction
    candidates = stars(image)
    distances, neighbors = cKDTree(candidates).query(prediction, k=2)
    pairs = []
    for pos, (d1, d2), (idx, _) in zip(hidden, distances, neighbors):
        if d1 > 9 or d2 < 16:
            continue
        p = measure(image, *candidates[idx])
        if p is not None:
            pairs.append((*pos, *p))
    return np.array(pairs).reshape(-1, 4)


def hide(cli, src, coords, dest):
    image = fits.getdata(src).copy()
    for x, y in np.rint(coords).astype(int):
        region = image[max(0, y-16):y+17, max(0, x-16):x+17]
        region[:] = np.median(region)
    fits.writeto(dest, image)
    remaining = guides(cli, dest)
    return not len(coords) or np.min(cKDTree(remaining).query(coords)[0]) > 15


def right(row, turned):
    return row['status'] == 'matched' and (float(row['a']) < 0) == turned


def residuals(row, pairs):
    a, b, x, y = [float(row[k]) for k in ('a', 'b', 'dx_px', 'dy_px')]
    prediction = pairs[:, :2] @ np.array([[a, b], [-b, a]]) + [x, y]
    return np.linalg.norm(prediction-pairs[:, 2:], axis=1)


def metrics(label, data, count):
    failures = []
    for region, selected, coverage in [('all', data, 0.8), ('corners', data[data[:, 6] == 1], 0.5)]:
        n = len(np.unique(selected[:, 0]))
        if n < count*coverage or (region == 'all' and len(selected) < 1000):
            failures.append(label+' coverage '+region)
        if not len(selected):
            print(label, region, 'no independent measurements')
            continue
        e = selected[:, 5]
        rms = np.sqrt(np.mean(e**2))
        print(label, region, 'frames', n, '/', count, 'measurements', len(e), 'rms', round(rms, 6),
              'median p95 max', np.round(np.percentile(e, [50, 95, 100]), 6))
        if not rms <= 0.5:
            failures.append(label+' RMS '+region)
    return failures


def evaluate(cli, files, out, work):
    start = time.monotonic()
    shifts = report(cli, 'shift', files, out/'shift.csv')
    rows = report(cli, 'similarity', files, out/'similarity.csv')
    ref = read(files[0])
    fixed = highpass(ref)
    hidden = withheld(ref)
    np.savetxt(out/'held.csv', hidden, delimiter=',', header='x,y', comments='')
    print('Independent reference stars withheld', len(hidden))
    failures = []
    if len(hidden) < 8:
        failures.append('fewer than 8 independent reference stars')
    reference = work/'reference.fit'
    if not hide(cli, files[0], hidden, reference):
        failures.append('reference guide leaked into evaluation')
    samples = {'raw': [], 'masked': []}
    audit = collections.defaultdict(list)
    h, w = ref.shape
    del ref
    with (out/'orientation.csv').open('x') as table:
        writer = csv.writer(table)
        writer.writerow(['light', 'direct', 'rotated', 'orientation', 'shift', 'similarity',
                         'masked', 'pairs', 'guide_check'])
        for j, path in enumerate(files[1:], 1):
            image = read(path)
            direct, reverse, ok, delta = orientation(image, fixed)
            turned = reverse > direct
            shift, row = shifts[j], rows[j]
            side = ('flipped' if turned else 'upright') if ok else 'uncertain'
            audit[side].append(j+1)
            check = 'n/a'
            status = 'n/a'
            pairs = np.empty((0, 4))
            if not ok:
                if row['status'] != 'unmatched' or shift['status'] != 'unmatched':
                    audit['accepted uncertain'].append(j+1)
            else:
                if not right(row, turned):
                    audit['raw orientation failure'].append(j+1)
                if shift['status'] != ('rotation' if turned else 'matched'):
                    audit['shift disagreement'].append(j+1)
                pairs = positions(image, hidden, turned, delta)
                target = work/'source.fit'
                clean = hide(cli, path, pairs[:, 2:], target)
                check = 'ok' if clean else 'leak'
                if not clean:
                    audit['mask guide leak'].append(j+1)
                masked = report(cli, 'similarity', [reference, target])[1]
                target.unlink()
                status = masked['status']
                if not right(masked, turned):
                    audit['masked orientation failure'].append(j+1)
                for label, model in [('raw', row), ('masked', masked)]:
                    if model['status'] != 'matched':
                        continue
                    for pair, err in zip(pairs, residuals(model, pairs)):
                        x, y = pair[:2]
                        corner = abs(x-(w-1)/2) > w/4 and abs(y-(h-1)/2) > h/4
                        samples[label].append([j+1, *pair, err, int(corner)])
            writer.writerow([j+1, direct, reverse, side, shift['status'], row['status'],
                             status, len(pairs), check])
            table.flush()
            if j % 25 == 0:
                print('targets', j, 'seconds', round(time.monotonic()-start, 1),
                      'pairs', len(samples['masked']))
    for label, indices in audit.items():
        normal = label in ('flipped', 'upright', 'uncertain')
        print(label, len(indices), '' if normal else indices[:24])
        if not normal:
            failures.append(label)
    for label, results in samples.items():
        data = np.array(results).reshape(-1, 7)
        np.savetxt(out/(label+'.csv'), data, delimiter=',', header='light,x,y,u,v,residual,corner', comments='')
        gaps = metrics(label, data, len(files)-1)
        if label == 'masked':
            failures.extend(gaps)
    return failures


def run(args):
    cli = args.cli.resolve(strict=True)
    root = args.raw.resolve(strict=True)
    out = args.out.resolve()
    out.mkdir(exist_ok=False)
    initial = digest(cli)
    print('Executable', initial)
    files = inventory(args.name, root, out)
    failures = calibrate(cli, args.name, files, out)
    with tempfile.TemporaryDirectory(prefix='masks-', dir=out) as folder:
        failures.extend(evaluate(cli, files['L'], out, Path(folder)))
    if args.name.startswith('hat') or args.name == 'tres1':
        with (out/'orientation.csv').open() as f:
            if not any(r['orientation'] == 'flipped' for r in csv.DictReader(f)):
                failures.append('no confident flip')
    assert digest(cli) == initial
    for name, checksum, *_ in json.loads((out/'inventory.json').read_text()):
        assert digest(root/name) == checksum
    print('Verified originals and executable after run')
    if failures:
        raise SystemExit('Failed gates: '+', '.join(failures))
    print('Reserved checks passed')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    parser = argparse.ArgumentParser()
    parser.add_argument('cli', type=Path)
    parser.add_argument('name', choices=NIGHTS)
    parser.add_argument('raw', type=Path)
    parser.add_argument('out', type=Path)
    run(parser.parse_args())
