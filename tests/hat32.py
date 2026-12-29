"""Camera and orientation diagnostics before the full BM-031 check.

Verify the original receipt, measure four predeclared raw exposures per
camera and report independent angles and anchors. No fits by either app.
"""
import argparse
from datetime import datetime
import hashlib
import io
import json
from pathlib import Path
import zipfile

from astropy.io import fits
import numpy as np

from flip_archive import members
from reserved import NIGHTS, digest, highpass, orientation, positions, withheld


def camera(name, archive, receipt):
    checksum, count, _ = NIGHTS[name]
    assert digest(receipt) == checksum
    rows = json.loads(receipt.read_bytes())
    lights = [r for r in rows if r[2].startswith('L')]
    assert len(lights) == count
    dates = [datetime.fromisoformat(r[3]) for r in lights]
    j = max(range(1, count), key=lambda k: dates[k]-dates[k-1])
    print(name, count, 'largest gap before', j+1, dates[j], flush=True)

    def decode(source, index):
        filename, wanted = lights[index][:2]
        contents = source.read(filename)
        assert hashlib.sha256(contents).hexdigest() == wanted
        return fits.getdata(io.BytesIO(contents)).astype('f4')

    with zipfile.ZipFile(archive) as source:
        assert {e.filename for e in members(source)} == {r[0] for r in rows}
        first = decode(source, 0)
        fixed = highpass(first)
        control = withheld(first)
        h, w = first.shape
        def corners(xy):
            return int(((np.abs(xy[:, 0]-(w-1)/2) > w/4)
                        & (np.abs(xy[:, 1]-(h-1)/2) > h/4)).sum())
        print('Reference', len(control), 'withheld,', corners(control), 'corner stars', flush=True)
        for i in [j-1, j, count-1]:
            image = decode(source, i)
            direct, reverse, ok, delta = orientation(image, fixed)
            side = 'flipped' if reverse > direct else 'upright'
            print(i+1, 'direct', round(direct, 5), 'reverse', round(reverse, 5),
                  side if ok else 'uncertain', 'displacement', delta, flush=True)
            if ok:
                pairs = positions(image, control, reverse > direct, delta)
                print('Independent positions', len(pairs), 'corner pairs', corners(pairs), flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('name', choices=['hat4000', 'hat11000', 'tres1'])
    arg.add_argument('archive', type=Path)
    arg.add_argument('receipt', type=Path)
    args = arg.parse_args()
    camera(args.name, args.archive, args.receipt)
