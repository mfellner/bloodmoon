"""Measure non-checkpoint median calibration on the verified LCO combined set."""
import argparse
import json
from pathlib import Path
import statistics
import tempfile

import lco


def measure_pair(binaries, combined, root):
    rows = json.loads(lco.MANIFEST.read_text())
    frames = [r for r in rows if r['split'] != 'control']
    roles = ''.join(r['role'] for r in frames)
    assert len(roles) == 62 and roles.count('L') == 17
    files = lco.reduced_files(combined, frames)
    args = ['--masters=median:median:median:night', *files]
    expected = lco.sha256(combined / 'master.fit')
    print('Expected SHA-256', expected, flush=True)
    stats = {key: [] for key in binaries}
    for i in range(6):
        order = list(binaries) if i % 2 == 0 else list(reversed(binaries))
        for key in order:
            name = ('warmup' if i == 0 else str(i)) + '-' + key
            target = root / (name + '.fit')
            measurement = lco.measure(binaries[key], root, name,
                                      ['calibrate', roles, 'mean', target, *args])
            if lco.sha256(target) != expected:
                raise RuntimeError(f'{name} differs from the independent reference run')
            target.unlink()
            if i:
                stats[key].append(measurement)
    for key, samples in stats.items():
        durations, peaks = zip(*samples)
        print(key, 'seconds minimum, median, maximum',
              *(round(v, 3) for v in (min(durations), statistics.median(durations), max(durations))),
              'maximum bytes', max(peaks))
    print('All 12 output files matched exactly')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('combined', type=Path)
    args = parser.parse_args()
    binaries = {'baseline': args.baseline.resolve(), 'candidate': args.candidate.resolve()}
    with tempfile.TemporaryDirectory() as work:
        measure_pair(binaries, args.combined.resolve(), Path(work))
