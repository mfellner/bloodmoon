"""Verify sensor phase, calibrated registration and recovery on field images."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import zipfile

from astropy.io import fits
import numpy as np
from scipy.ndimage import convolve, shift


def reference(array, header):
    pattern = np.array(list(header['BAYERPAT'])).reshape(2, 2)
    offsets = (-header.get('YBAYROFF', 0), -header.get('XBAYROFF', 0))
    pattern = np.roll(pattern, offsets, axis=(0, 1))
    h, w = array.shape
    grid = np.tile(pattern, ((h+1)//2, (w+1)//2))[:h, :w]
    if header.get('ROWORDER') == 'BOTTOM-UP':
        grid = grid[::-1]

    def sums(values):
        return convolve(values.astype('f8'), np.ones((3, 3)), mode='constant', cval=0.)

    output = []
    for channel in 'RGB':
        select = grid == channel
        output.append(np.where(select, array, sums(select*array)/sums(select)))
    return np.array(output, dtype='f4')


def compare(cli, patterns, sample):
    if not __debug__:
        raise RuntimeError('Enable assertions for this test')
    for path, digest in [
        (patterns, '8fc1861d26596a69f7523c7e83d38ddd5458eb7952af4d81896c5bc6c72d854f'),
        (sample, '2cd0234daff6cc08a0f88d3d82a07be6f0276313fa1e87d29b9534f4f30e76b7'),
    ]:
        with path.open('rb') as f:
            h = hashlib.sha256()
            for chunk in iter(lambda: f.read(1024**2), b''):
                h.update(chunk)
        assert h.hexdigest() == digest, path.name
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)

        def run(*args, expected=0):
            r = subprocess.run([cli, *args], cwd=root, capture_output=True, timeout=180)
            assert r.returncode == expected, (args[:3], r.returncode, r.stderr)
            return r

        count = 0
        with tarfile.open(patterns) as archive:
            for member in archive:
                if not member.isfile():
                    continue
                source = root / f'pattern-{count}.fit'
                source.write_bytes(archive.extractfile(member).read())
                out = root / f'color-{count}.fit'
                run('process', source, out, 'debayer=auto')
                ref = reference(*fits.getdata(source, header=True))
                np.testing.assert_array_equal(fits.getdata(out), ref)
                count += 1
        assert count == 9
        print('Nine sensor pattern charts agree exactly')
        with zipfile.ZipFile(sample) as archive:
            for name in archive.namelist():
                leaf = Path(name.replace('\\', '/')).name
                if leaf.endswith('.fits'):
                    with (root / leaf).open('xb') as f:
                        f.write(archive.read(name))
        lights = sorted(root.glob('Light*.fits'))
        assert len(lights) == 41
        run('stack', 'mean', 'raw.fit', *lights)
        data, hdr = fits.getdata(root / 'raw.fit', header=True)
        assert hdr['BAYERPAT'] == 'RGGB'
        total = sum(fits.getdata(p).astype('f8') for p in lights)
        np.testing.assert_array_equal(data, (total/len(lights)).astype('f4'))
        print('Unaligned raw master', data.size, 'exact samples')

        # Compare an odd-origin crop against its original site colors.
        # Rotate the independently interpolated RGB reference. The CLI
        # rotates the raw mosaic first, then reopens it for interpolation.
        area = data[401:445,501:574]
        expected = np.rot90(reference(area, {'BAYERPAT':'BGGR'}), -1, axes=(1,2))
        run('process','raw.fit','cropped.fit','crop=501,401,73,44','rotate=90')
        run('process','cropped.fit','color.fit','debayer=auto')
        np.testing.assert_array_equal(fits.getdata(root/'color.fit'), expected)
        print('Reopened rotated crop', expected.size, 'exact color samples')

        a, b = lights[0], lights[-1]
        run('calibrate', 'LLD', 'mean', 'wrong.fit', '--masters=median:median:median:night',
            a, b, 'dark0010.fits', expected=1)
        assert not (root/'wrong.fit').exists()
        # The archive bias and flat disagree with each other and the lights.
        # Reject the original combination before creating any checkpoint.
        assert [fits.getval(root/name, 'ISOSPEED') for name in
                (a, b, 'bias0010.fits', 'flat.fits')] == [500, 500, 200, 23]
        move = '--track=0.5,-0.75'
        bad = run('calibrate', 'LLBF', 'mean', 'incompatible.fit',
                  '--checkpoint=incompatible.bmresume', move,
                  a, b, 'bias0010.fits', 'flat.fits', expected=1)
        assert b'ISOSPEED' in bad.stderr and not list(root.glob('incompatible*'))
        print('Refused incompatible M51 bias and flat before writing')

        # Use generated, nonuniform calibration planes for the arithmetic
        # check on the real photos. Do not relabel the mismatched originals.
        y, x = np.indices(data.shape, dtype=np.float32, sparse=True)
        bias = 256 + (3*x + y) % 17
        flat = 8000 + 4*x + 2*y
        for name, plane in [('bias', bias), ('flat', flat+bias)]:
            header = fits.Header({'ISOSPEED': 500, 'BAYERPAT': 'RGGB', 'IMAGETYP': name.upper(),
                                  'XBINNING': 1, 'YBINNING': 1})
            fits.writeto(root/('generated-'+name+'.fits'), plane, header)
        scale = (flat.astype('f8')/flat.mean(dtype='f8')).astype('f4')
        for calibrated in (False, True):
            target = root / f'rgb-{calibrated}.fits'
            if calibrated:
                for output in (target, root/'retry.fits'):
                    run('calibrate', 'LLBF', 'mean', output, '--checkpoint=color.bmresume',
                        move, a, b, 'generated-bias.fits', 'generated-flat.fits')
                assert (root/'retry.fits').read_bytes() == target.read_bytes()
            else:
                run('stack', 'mean', target, move, a, b)

            def rgb(path):
                raw, h = fits.getdata(path, header=True)
                linear = (raw.astype('f4')-bias)/scale if calibrated else raw
                return reference(linear, h)

            expected = rgb(a)
            other = rgb(b)
            for i in range(3):
                moved = shift(other[i], (0.75, -0.5), order=1, mode='constant', cval=np.nan)
                expected[i] = np.where(np.isnan(moved), expected[i], (expected[i]+moved)*0.5)
            result, h = fits.getdata(target, header=True)
            assert 'BAYERPAT' not in h
            print('Synthetic calibration', calibrated, result.size, 'samples, unequal',
                  np.count_nonzero(result != expected), 'max error', np.max(abs(result-expected)))
            np.testing.assert_array_max_ulp(result, expected, 1)


if __name__ == '__main__':
    compare(*(Path(p).resolve() for p in sys.argv[1:]))
