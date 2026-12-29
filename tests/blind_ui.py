"""Audit the Mac worker, keyboard cancellation and replay using TESS sector 1 FFI 01."""
import argparse
from collections import defaultdict
import math
from pathlib import Path
import shutil
import subprocess
import tempfile

from sutherland_ui import build, sha256


def run(binary, image, index, expected, target, width):
    target.mkdir()
    for name in ['index.bmsky', 'changed.bmsky']:
        shutil.copyfile(index, target/name)
    flag = '--compact' if width == 760 else '--default'
    with (target/'trial.log').open('x') as out:
        subprocess.run([binary, image, flag, '--headless-render', 'view.png', '--frames', '2048'],
                       cwd=target, timeout=60, stdout=out, check=True)
    for name in ['result.fit', 'replayed.fit']:
        assert sha256(target/name) == expected
    assert not list(target.glob('*.bmsky'))
    timing = defaultdict(list)
    for line in (target/'trial.log').read_text().splitlines():
        label, _, ns = line.rpartition(',')
        if label and ns.isdigit():
            timing[label].append(int(ns)/1e6)
    for key in ['Start', 'Paint', 'Pause', 'Cancel', 'Quiescent', 'Total']:
        times = timing[key]
        assert len(times) >= 5 if key == 'Paint' else len(times) == 1
        p95 = sorted(times)[math.ceil(len(times)*.95)-1]
        print(width, key, len(times), 'p95', round(p95, 2), 'max', round(max(times), 2), 'ms')
        if key != 'Total':
            assert max(times) <= 500
            if key not in ('Cancel','Quiescent'):
                assert p95 <= 100
    print(width, 'Exact FITS export, reopen, undo, redo and history replay', expected)


def main():
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['image', 'index', 'expected', 'target']:
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    args.target.mkdir()
    with tempfile.TemporaryDirectory() as work:
        app = Path(work)/'app'
        build(app, template='blind_ui.blood.in')
        for width in [760, 1170]:
            run(app/'trial', args.image.resolve(), args.index, sha256(args.expected),
                args.target/str(width), width)


if __name__ == '__main__':
    main()
