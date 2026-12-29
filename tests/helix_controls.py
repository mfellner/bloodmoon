"""Small independent calendar and sealed-evidence controls. No archive pixels."""
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from astropy.io import fits

import helix
from dslr import sha


def synthetic(cli, lab):
    files = []
    for i, (role, level, hour) in enumerate(zip('LLBDDF', (112, 108, 10, 10, 14, 1010),
                                               (10, 11, 3, 4, 17, 5), strict=True)):
        image = np.full((20, 20), level, dtype='u2')
        p = lab/f'frame{i}.fits.fz'
        h = fits.Header()
        h['DATE-OBS'] = f'2026-08-31T{hour:02}:01:00'
        h['OBSTYPE'] = dict(L='EXPOSE', B='BIAS', F='SKYFLAT', D='DARK')[role]
        h['EXPTIME'] = dict(L=300., B=0., F=2., D=300.)[role]
        h['OBJECT'] = 'SYNTHETIC'
        h['FILTER'] = 'SII' if role in 'LF' else 'opaque'
        h['INSTRUME'] = 'sq40'
        h['GAIN'], h['CCDSTEMP'], h['CCDSUM'] = .78, 1., '1 1'
        h['CONFMODE'], h['NSUBREAD'], h['SUBREAD'] = 'central30x30', 1, False
        h['DATASEC'] = h['TRIMSEC'] = '[1:20,1:20]'
        fits.HDUList([fits.PrimaryHDU(), fits.CompImageHDU(
            image, header=h, compression_type='RICE_1')]).writeto(p, checksum=True)
        files.append(p)
    before = list(map(sha, files))
    cmd = helix.command(files, 'LLBDDF', 'master.fit')
    subprocess.run([cli, *cmd], cwd=lab, check=True, timeout=30)
    # A noon cut that silently loses the final dark would return 100.
    np.testing.assert_array_equal(fits.getdata(lab/'master.fit'), np.full((20, 20), 98., dtype='f4'))
    helix.refusals(cli, files, 'LLBDDF', lab)
    assert before == list(map(sha, files))


def guards(lab):
    assert len(helix.inventory()) == 55 and helix.SAMPLES == 293760000
    for width, upper, accept in [(.98, 1., True), (1.02, 1.03, True),
                                 (1.021, 1.2, False), (.979, 1., False), (1., .99844, False)]:
        try:
            helix.quality_guard(dict(paired_95=dict(width=[width]*3, snr=[.97, .94, upper])))
        except AssertionError:
            assert not accept
        else:
            assert accept
    (lab/'audit').mkdir()
    try:
        helix.require_audit(lab)
    except FileNotFoundError as e:
        assert Path(e.filename).name == 'complete.json'
    else:
        raise AssertionError('Incomplete audit admitted')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as work:
        guards(Path(work))
        synthetic(Path(sys.argv[1]).resolve(), Path(work))
    print('Calendar, safety and evidence controls passed')
