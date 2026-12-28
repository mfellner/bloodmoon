"""Cross-check lossless row-compressed FITS against Astropy/CFITSIO."""
from pathlib import Path
import subprocess
import sys
import tempfile

from astropy.io import fits
import numpy as np


def main(executable):
    if not __debug__:
        raise RuntimeError("Enable assertions for this test")
    cli = Path(executable).resolve()
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)

        def run(*args, expected=0):
            r = subprocess.run([cli, *args], cwd=root, capture_output=True, timeout=90)
            assert r.returncode == expected, (args[:3], r.returncode, r.stderr)

        def pack(name, array, **kwargs):
            hdu = fits.CompImageHDU(array, compression_type='RICE_1')
            hdu.header['OBJECT'] = 'Science test'
            hdu.header['CRVAL1'] = 122.375
            for key, value in kwargs.items():
                hdu.header[key] = value
            hdu.writeto(root / name)

        rng = np.random.default_rng(9183)
        samples = rng.integers(-32768, 32768, (501, 317), dtype='i2')
        samples[0] = -32768
        samples[1] = np.arange(317)
        samples[2, ::2] = 32767
        samples[2, 1::2] = -32768
        samples[3] = 0
        data = [samples, samples.astype('u2'), samples.copy()]
        refs = []
        for i, a in enumerate(data):
            name = f'source{i}.fits.fz'
            pack(name, a, **({'BSCALE': 0.125, 'BZERO': -120.25} if i == 2 else {}))
            source = root / name
            before = source.read_bytes()
            ref = fits.getdata(source).astype('f4')
            refs.append(ref)
            run('process', name, f'out{i}.fits')
            found, header = fits.getdata(root / f'out{i}.fits', header=True)
            np.testing.assert_array_equal(found, ref)
            assert header['OBJECT'] == 'Science test' and header['CRVAL1'] == 122.375
            for key in ('ZIMAGE', 'ZTILE1', 'BZERO', 'TFIELDS', 'PCOUNT', 'ZCMPTYPE', 'ZBITPIX'):
                assert key not in header, key
            assert before == source.read_bytes()
        files = [f'source{i}.fits.fz' for i in range(3)]
        run('stack', 'mean', 'stack.fits', *files)
        run('resume', 'mean', 'tile.bmresume', 'resume.fits', *files)
        run('resume', 'mean', 'tile.bmresume', 'again.fits', *files)
        np.testing.assert_array_equal(fits.getdata(root/'stack.fits'),
                                      np.mean(refs, axis=0, dtype='f8').astype('f4'))
        assert (root/'stack.fits').read_bytes() == (root/'resume.fits').read_bytes()
        assert (root/'stack.fits').read_bytes() == (root/'again.fits').read_bytes()

        # Astropy's C Rice encoder supplies a different legal block size.
        # Verify it independently before asking the application to decode.
        from astropy.io.fits.hdu.compressed._codecs import Rice1
        codec = Rice1(blocksize=16, bytepix=2, tilesize=samples.shape[1])
        with fits.open(root/files[0], disable_image_compression=True) as hdus:
            table = hdus[1]
            for i, row in enumerate(samples):
                tile = np.frombuffer(codec.encode(row), dtype='u1')
                np.testing.assert_array_equal(codec.decode(tile),row)
                table.data['COMPRESSED_DATA'][i] = tile
            table.header['ZVAL1'] = 16
            hdus.writeto(root/'blocks.fz')
        np.testing.assert_array_equal(fits.getdata(root/'blocks.fz'),samples)
        variants = [
            ('reordered',{'ZNAME1':'BYTEPIX','ZVAL1':2,'ZNAME2':'BLOCKSIZE','ZVAL2':32}),
            ('defaults',{'ZTILE1':None,'ZTILE2':None,'ZNAME1':'BYTEPIX','ZVAL1':2,
                         'ZNAME2':None,'ZVAL2':None}),
            ('missing',{'ZNAME2':None,'ZVAL2':None}),
            ('duplicate',{'ZNAME1':'BYTEPIX','ZVAL1':2}),
            ('partial',{'ZTILE1':None}),
            ('incomplete',{'ZVAL1':None}),
            ('illegal',{'ZVAL1':24}),
        ]
        for name, changes in variants:
            with fits.open(root/files[0], disable_image_compression=True) as hdus:
                for key, value in changes.items():
                    if value is None:
                        del hdus[1].header[key]
                    else:
                        hdus[1].header[key] = value
                hdus.writeto(root/(name+'.fz'))
        for name in ['blocks','reordered','defaults']:
            run('process',name+'.fz',name+'.fits')
            np.testing.assert_array_equal(fits.getdata(root/(name+'.fits')),samples)
        run('stack','mean','mixed.fits','blocks.fz','defaults.fz','reordered.fz')
        np.testing.assert_array_equal(fits.getdata(root/'mixed.fits'),samples)
        for name in ['missing','duplicate','partial','incomplete','illegal']:
            run('process',name+'.fz',name+'.fits',expected=1)
            assert not (root/(name+'.fits')).exists()

        buf = (root/files[0]).read_bytes()
        with fits.open(root/files[0], disable_image_compression=True) as hdus:
            at = hdus[1].fileinfo()['datLoc']
        bad = [buf[:at+1], buf[:at]+bytes(4)+buf[at+4:],
               buf[:at+4]+b'\xff'*4+buf[at+8:], buf.replace(b'RICE_1', b'GZIP_1', 1)]
        for k, b in enumerate(bad):
            path = root / f'bad{k}.fits.fz'
            path.write_bytes(b)
            run('process', path, 'error.fits', expected=1)
            assert not (root/'error.fits').exists() and path.read_bytes() == b
        # Exact tile boundary, three tiles of constant but distinct rows.
        # Overlap the last row of the previous tile and skip a later one.
        # Each local range alone still consists entirely of valid Rice rows.
        rows = np.broadcast_to(np.arange(1536, dtype='i2')[:, None], (1536, 256)).copy()
        pack("rows.fit.fz", rows)
        with fits.open(root/"rows.fit.fz", disable_image_compression=True) as hdus:
            table = hdus[1].fileinfo()['datLoc']
        overlapping = bytearray((root/"rows.fit.fz").read_bytes())
        refs = np.frombuffer(overlapping, dtype=">i4", count=3072, offset=table).reshape(-1, 2)
        assert np.all(refs[:, 0] == refs[0, 0])
        refs[512:1024, 1] -= refs[0, 0]
        (root/"repeat.fit.fz").write_bytes(overlapping)
        run('stack', 'mean', 'overlap.fits', 'rows.fit.fz', 'repeat.fit.fz', expected=1)
        assert not (root/'overlap.fits').exists()
        (root/'batch').mkdir()
        run('batch', 'batch', '{name}.fits', '--', 'rows.fit.fz')
        np.testing.assert_array_equal(fits.getdata(root/'batch/rows.fits'), rows)
        run('process', 'rows.fit.fz', 'unsupported.fits.fz', expected=1)
        assert not (root/'unsupported.fits.fz').exists()
        print('Verified signed, unsigned, scaled and wrapped rows, corrupted inputs and tiled recovery')


if __name__ == '__main__':
    main(sys.argv[1])
