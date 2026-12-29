"""Verify active ADU, metadata and refusal paths on a four-amplifier FITS."""
import argparse
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from astropy.io import fits

from dslr import sha
from sinistro import SECTIONS, selection


def planted(path, problem=''):
    header = fits.Header({'CCDSUM': '2 2', 'INSTRUME': 'fa03', 'TRIMSEC': '[1:1024,1:1024]',
                          'CCDSEC': '[1025:3072, 1025:3072]', 'OBSTYPE': 'EXPOSE',
                          'CONFMODE': 'central_2k_2x2', 'GAIN': 0., 'FILTER': 'w',
                          'DATE-OBS': '2024-08-31T23:59:53.425', 'EXPTIME': 110.,
                          'CRPIX1': 512., 'CRPIX2': 512., 'CD1_1': .0002161, 'CD2_2': -.0002161,
                          'BIASSEC': 'UNKNOWN', 'DATASEC': '[1:1088,1:1044]'})
    if problem in ('alternate', 'alternate-bad'):
        header['DATASEC'] = '[1:2080,1:2058]'
    if problem == 'unrecognized':
        header['DATASEC'] = '[1:2080,1:2057]'
    if problem == 'mode':
        header['CONFMODE'] = 'full_frame'
    items = [fits.PrimaryHDU(np.empty((0, 0), dtype='u2'), header=header)]
    y, x = np.indices((522, 544))
    sums = []
    for k in range(1, 5):
        a = ((k*7341+y*401+x*31) % 65536).astype('u2')
        a[512:, :] = a[:, 512:] = 47777
        a[0, 0] = k
        a[511, 511] = 65535 if k == 4 else 0
        words = (a.astype('i4')-32768).astype('>i2').view('>u4')
        total = int(words.sum(dtype='u8'))
        while total >> 32:
            total = (total & 0xffffffff)+(total >> 32)
        sums.append(str(total))
        amp = fits.CompImageHDU(a, compression_type='RICE_1', name='SCI')
        for key, value in (('EXTVER', k), ('DETSEC', SECTIONS[k-1]), ('CCDSUM', '2 2'),
                           ('DATASEC', '[1:512,1:512]'), ('BIASSEC', '[520:540,1:512]'),
                           ('GAIN', 6.1+k*.1)):
            amp.header[key] = value
        if k == 3:
            if problem == 'order':
                amp.header['EXTVER'] = 1
            if problem == 'flip':
                amp.header['DETSEC'] = SECTIONS[1]
            if problem in ('shape', 'alternate-bad'):
                amp.header['DATASEC'] = '[1:511,1:512]'
            if problem == 'gain':
                amp.header['GAIN'] = 0.
        items.append(amp)
    if problem == 'swap':
        items[2], items[3] = items[3], items[2]
    fits.HDUList(items).writeto(path, checksum=True)
    # Set the original signed data sum as well as a checksum of the archived table.
    with fits.open(path, mode='update', disable_image_compression=True) as hdus:
        for i, hdu in enumerate(hdus):
            if i:
                hdu.header['ZDATASUM'] = sums[i-1]
            if problem == 'duplicate' and i == 3:
                # The CompImageHDU writer deduplicates before compression.
                hdu.header.append(('DETSEC', SECTIONS[2]))
            if problem == 'decoded' and i == 2:
                hdu.header['ZDATASUM'] = '1'
            hdu.add_checksum()
    if problem == 'primary':
        # Isolate a missing DATASUM even though the primary checksum still passes.
        with fits.open(path, disable_image_compression=True) as hdus:
            size = hdus[1].fileinfo()['hdrLoc']
            del hdus[0].header['DATASUM']
            hdus[0].add_checksum(override_datasum=True)
            data = hdus[0].header.tostring().encode('ascii')
            assert len(data) == size
        with path.open('r+b') as out:
            out.write(data)
        with fits.open(path, disable_image_compression=True) as hdus:
            assert hdus[0].verify_checksum() == 1 and hdus[0].verify_datasum() == 2
    if problem == 'missing':
        # The FITS writer regenerates removed checksum cards on close.
        with fits.open(path, disable_image_compression=True) as hdus:
            address = hdus[1].fileinfo()['hdrLoc']
            offsets = [address+hdus[1].header.index(key)*80 for key in ('CHECKSUM', 'DATASUM')]
        with path.open('r+b') as out:
            for card in offsets:
                out.seek(card)
                out.write(b' '*80)
        with fits.open(path, disable_image_compression=True) as hdus:
            assert hdus[1].verify_checksum() == hdus[1].verify_datasum() == 2
    if problem == 'duplicate':
        with fits.open(path, disable_image_compression=True) as hdus:
            assert hdus[3].header.count('DETSEC') == 2 and hdus[3].verify_checksum() == 1
    if problem == 'stored':
        with fits.open(path, disable_image_compression=True) as hdus:
            address = hdus[3].fileinfo()['datLoc']+522*8+9
        with path.open('r+b') as out:
            out.seek(address)
            value = out.read(1)[0]
            out.seek(address)
            out.write(bytes([value ^ 1]))
    elif problem == 'extra':
        with path.open('ab') as out:
            out.write(bytes(2880))
    elif problem == 'short':
        with path.open('r+b') as out:
            out.truncate(path.stat().st_size-1)


def detector(source):
    with fits.open(source) as hdus:
        # Primary detector sections are one-based, unbinned and inclusive.
        # Independently slice and flip the four active quadrants.
        a, b, c, d = (hdu.data[:512, :512].copy() for hdu in hdus[1:])
        return np.block([[b, c[:, ::-1]], [a[::-1], d[::-1, ::-1]]])


def compare(source, image):
    expected = detector(source)
    result, h = fits.getdata(image, header=True)
    assert h['BITPIX'] == -32 and result.shape == (1024, 1024)
    np.testing.assert_array_equal(result, expected)
    with fits.open(source) as hdus:
        original = hdus[0].header
        for key in ('CCDSEC', 'CCDSUM', 'OBSTYPE', 'DATE-OBS', 'EXPTIME', 'INSTRUME', 'FILTER',
                    'CONFMODE', 'CRPIX1', 'CRPIX2', 'CD1_1', 'CD2_2', 'SATURATE', 'MAXLIN'):
            if key in original:
                assert h[key] == original[key], key
        for i in range(1, 5):
            assert h[f'BMGAIN{i}'] == hdus[i].header['GAIN']
    assert h['DATASEC'] == h['TRIMSEC'] == '[1:1024,1:1024]'
    assert h['BMCKSUM'] == 'PASS'
    assert all(key not in h for key in ('CHECKSUM', 'DATASUM', 'ZDATASUM', 'BIASSEC', 'BZERO',
                                        'BSCALE', 'EXTVER', 'EXTNAME', 'GAIN', 'DETSEC'))


def run(cli, source, root):
    before = sha(source)
    dest = root/'result.fit'
    cmd = [cli, 'process', source, dest]
    subprocess.run(cmd, check=True, timeout=60, cwd=root)
    compare(source, dest)
    saved = sha(dest)
    assert subprocess.run(cmd, capture_output=True, timeout=60, cwd=root).returncode == 1
    assert sha(dest) == saved and sha(source) == before
    # A single SCI plane would show only one quadrant of this file.
    plane = root/'invalid.fit'
    assert subprocess.run([cli, 'plane', source, 'SCI', plane], capture_output=True,
                          timeout=30, cwd=root).returncode == 1
    assert not plane.exists()
    for mode in ('info', 'header'):
        opened = subprocess.run([cli, mode, source], capture_output=True, check=True, timeout=30, cwd=root)
        saved_info = subprocess.run([cli, mode, dest], capture_output=True, check=True, timeout=30, cwd=root)
        assert opened.stdout == saved_info.stdout and opened.stdout
    folder = root/'batch'
    folder.mkdir()
    subprocess.run([cli, 'batch', folder, '{name}.fits', '--', source],
                   capture_output=True, check=True, timeout=30, cwd=root)
    assert [sha(p) for p in folder.iterdir()] == [saved]
    assert before == sha(source)
    return saved


def check(cli, base, raw=None):
    base.mkdir()
    source = base/'four.fits.fz'
    planted(source)
    print('Planted corners and edges', run(cli, source, base))
    variant = base/'alternate'
    variant.mkdir()
    second = variant/'four.fits.fz'
    planted(second, 'alternate')
    assert run(cli, second, variant) == sha(base/'result.fit')
    print('Both recognized empty-primary DATASEC values yield identical active images')
    for reason in ('unrecognized', 'alternate-bad', 'mode', 'order', 'swap', 'duplicate', 'flip', 'shape', 'gain', 'primary',
                   'missing', 'stored', 'decoded', 'short', 'extra'):
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            src = Path(tmp)/'bad.fits.fz'
            planted(src, reason)
            dest = Path(tmp)/'refused.fit'
            before = sha(src)
            job = subprocess.run([cli, 'process', src, dest], capture_output=True, timeout=30)
            assert job.returncode == 1 and not dest.exists() and sha(src) == before, reason
            print(reason, job.stderr.decode().splitlines()[0][:60])
    if raw is not None:
        real = base/'first'
        real.mkdir()
        source = raw/selection('development')[0][1]
        print('Actual source', sha(source), 'exact export', run(cli, source, real))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli', type=Path)
    arg.add_argument('out', type=Path)
    arg.add_argument('--raw', type=Path)
    a = arg.parse_args()
    check(a.cli.resolve(), a.out.resolve(), a.raw.resolve() if a.raw else None)
