"""Exercise calibration refusals on small images with public development headers."""
import argparse
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from astropy.io import fits

import mono_night
import ngc896
import sutherland
from dslr import sha
from flip_siril import write


def control(cli, raw, lab):
    selected, _ = ngc896.inventory('development')
    chosen = [*selected[:2], *[next(r for r in selected if r[3] == c) for c in 'BDF']]
    originals = [raw/r[1] for r in chosen]
    before = list(map(sha, originals))
    group = []
    for k, (p, value) in enumerate(zip(originals, [112, 108, 10, 12, 1010], strict=True)):
        h = fits.getheader(p, 1)
        for key in ('CHECKSUM', 'DATASUM', 'BZERO', 'BSCALE'):
            h.remove(key, ignore_missing=True)
        h['DATASEC'] = h['TRIMSEC'] = '[1:20,1:20]'
        image = np.full((20, 20), value, dtype='u2')
        part = lab/f'tiny{k}.fits.fz'
        fits.HDUList([fits.PrimaryHDU(), fits.CompImageHDU(
            image, header=h, compression_type='RICE_1')]).writeto(part, checksum=True)
        group.append(part)
    # The constant flat cancels in normalization. A one-read dark includes
    # the pedestal. For this control, not supplying a bias is legal.
    for roles, paths, name in [('LLBDF', group, 'master.fit'), ('LLDF', group[:2]+group[3:], 'matched.fit')]:
        cmd = sutherland.command(paths, roles, name)
        subprocess.run([cli, *cmd], cwd=lab, check=True, timeout=30)
        np.testing.assert_array_equal(fits.getdata(lab/name), np.full((20, 20), 98., dtype='f4'))
    mono_night.refusals(cli, group, 'LLBDF', lab)
    assert before == list(map(sha, originals))

    product = lab/'average.fit'
    fits.writeto(product, np.ones(mono_night.SIZE, dtype='f4'))
    receipt = mono_night.identity(product)
    write(lab/'result.json', receipt)
    assert mono_night.verify_master(lab) == receipt
    with fits.open(product, mode='update') as hdus:
        hdus[0].data[0, 0] = 2.
    try:
        mono_night.verify_master(lab)
    except AssertionError:
        print('A changed warm master was rejected')
    else:
        raise AssertionError('Changed master accepted')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli', type=Path)
    arg.add_argument('raw', type=Path)
    a = arg.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        control(a.cli.resolve(), a.raw.resolve(), Path(tmp))
