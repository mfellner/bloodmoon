"""Audit small rotations on upright frames using independently selected stars.

The original half-turn gate is unchanged. For each frame compare the best
possible constant translation at all measured positions with a similarity
fit predicting one withheld measurement at a time. This uses no engine
positions or matching results to estimate either model.
"""
import csv
from pathlib import Path
import sys
import numpy as np


def audit(folder):
    pairs = np.loadtxt(folder/'masked.csv', delimiter=',', skiprows=1)
    with (folder/'orientation.csv').open() as f:
        frames = list(csv.DictReader(f))
    assert len(frames) == 192 and all(r['orientation'] == 'upright' for r in frames)
    for status in ('matched', 'rotation'):
        result = []
        for row in frames:
            if row['shift'] != status:
                continue
            group = pairs[pairs[:, 0] == int(row['light'])]
            assert len(group) >= 3
            a = group[:, 1]+1j*group[:, 2]
            b = group[:, 3]+1j*group[:, 4]
            drift = b-a
            shift_rms = np.sqrt(np.mean(np.abs(drift-drift.mean())**2))
            errors, angles = [], []
            for j in range(len(group)):
                x, y = np.delete(a, j), np.delete(b, j)
                u = x-x.mean()
                slope = np.vdot(u, y-y.mean())/np.vdot(u, u)
                errors.append(abs(slope*(a[j]-x.mean())+y.mean()-b[j]))
                angles.append(np.degrees(np.angle(slope)))
            result.append([len(group), shift_rms, np.sqrt(np.mean(np.square(errors))), np.median(angles)])
        values = np.array(result)
        print(status, len(result), 'stars, best translation RMS, leave-one-out similarity RMS, angle deg')
        print(np.round(np.percentile(values, [0, 50, 100], axis=0), 6))
        print('translation RMS > 1 px', np.count_nonzero(values[:, 1] > 1),
              'similarity better', np.count_nonzero(values[:, 2] < values[:, 1]))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    audit(Path(sys.argv[1]))
