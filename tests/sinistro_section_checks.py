"""Exercise common detector margins with a planted four-amp file, never originals."""
import argparse
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from astropy.io import fits

from dslr import sha
from sinistro_cli import compare, planted


def check(cli, root):
    raw = root/'plant.fits.fz'
    full = root/'full.fits'
    kept = root/'trim.fits'
    planted(raw)
    before = sha(raw)
    subprocess.run([cli, 'process', raw, full], check=True, timeout=30)
    compare(raw, full)
    assembled = sha(full)
    subprocess.run([cli, 'process', full, kept, 'trimsec=0,1,0,1'], check=True, timeout=30)
    assert before == sha(raw) and assembled == sha(full)
    values, header = fits.getdata(kept, header=True)
    truth, original = fits.getdata(full, header=True)
    np.testing.assert_array_equal(values, truth[1:-1])
    assert header['BMGRID'] == '1024,1024,0,1,1,2'
    for k in ('DATE-OBS', 'EXPTIME', 'INSTRUME', 'FILTER', 'BMGAIN1', 'BMGAIN2', 'BMGAIN3', 'BMGAIN4'):
        assert header.get(k) == original[k], k
    print('Four amplifiers, explicit grid, clock and every retained sample verified')


if __name__ == '__main__':
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli', type=lambda v: Path(v).resolve())
    with tempfile.TemporaryDirectory() as folder:
        check(arg.parse_args().cli, Path(folder))
