"""Compare complete Canon raw planes with LibRaw. No images are distributed."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile

from astropy.io import fits
import numpy as np
import rawpy


TRACKING = Path(__file__).resolve().parents[1] / 'tracking'
M17 = json.loads((TRACKING/'m17.json').read_text())
CANON = json.loads((TRACKING/'canon.json').read_text())


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def check(cli, path, digest, scratch, *, expected=None, reduced=False):
    assert sha(path) == digest
    target = scratch/'test.fits'
    proc = subprocess.run([cli, 'process', path, target], cwd=scratch,
                          capture_output=True, timeout=180)
    assert sha(path) == digest
    if reduced:
        assert proc.returncode == 1 and not target.exists()
        print(path.name, 'reduced RAW refused')
        return 0
    assert proc.returncode == 0, path.name
    with rawpy.imread(str(path)) as reference, fits.open(target) as hdus:
        data, header = hdus[0].data, hdus[0].header
        assert data.ndim == 2 and header['BITPIX'] == -32
        assert data.shape == reference.raw_image.shape
        np.testing.assert_array_equal(data, reference.raw_image)
        pattern = ''.join(chr(reference.color_desc[k]) for k in reference.raw_pattern.flat)
        assert header['BAYERPAT'] == pattern
        assert 'DATE-OBS' not in header and 'TIMESYS' not in header
        if expected is not None:
            assert header['ISOSPEED'] == expected['ISO']
            assert math.isclose(header['EXPTIME'], expected['ExposureTime'], rel_tol=1e-8)
            assert header['DATE-LOC'] == expected['DateTimeOriginal']
            assert header['INSTRUME'] == 'Canon EOS 5D Mark II'
            assert header['TRIMSEC'] == '[169:5784,57:3800]'
        n = data.size
        print(path.name, n, pattern, header.get('TRIMSEC'), 'equal', flush=True)
    target.unlink()
    return n


def main():
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cli', type=Path)
    parser.add_argument('--canon', type=Path, help='numbered raw.pixls.us originals')
    parser.add_argument('--m17', type=Path, help='M17 originals with IMG_ filenames')
    parser.add_argument('--split', choices=['development','validation','combined'],
                        default='development')
    args = parser.parse_args()
    if not args.canon and not args.m17:
        parser.error('Include at least one test collection')
    print('rawpy', rawpy.__version__, 'LibRaw', rawpy.libraw_version)
    cli = args.cli.resolve()
    with tempfile.TemporaryDirectory() as work:
        scratch = Path(work)
        if args.canon:
            total = 0
            for r in CANON:
                path = args.canon.resolve()/f"{int(r['id'])}.CR2"
                assert path.stat().st_size == r['size']
                total += check(cli, path, r['sha256'], scratch, reduced=r['id']==2102)
            print('Camera samples', total)
        if args.m17:
            rows = [r for r in M17 if args.split in ('combined', r['split'])]
            assert len(rows) == {'development':46,'validation':12,'combined':58}[args.split]
            total = 0
            for r in rows:
                name = r['FileName']
                assert name.startswith('IMG_') and name.endswith('.CR2') and name[4:-4].isdigit()
                total += check(cli, args.m17.resolve()/name, r['sha256'], scratch, expected=r)
            print('M17', args.split, 'equal sensor samples', total)


if __name__ == '__main__':
    main()
