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
            return r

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

        # A camera may sum several short integrations into signed 32-bit
        # storage while keeping the same pedestal as its 16-bit masters.
        wide = rng.integers(-32768, 294903, (503, 317), dtype='i4')
        wide[0] = -32768
        wide[1] = np.arange(317)*3
        wide[2, ::2] = 294902
        wide[2, 1::2] = -32768
        wide[3, ::2] = 16744448
        wide[3, 1::2] = -16744448
        pack('wide.fz', wide, BZERO=32768, NSUBREAD=5, SUBREAD=True)
        reference = wide.astype('f8') + 32768
        np.testing.assert_array_equal(fits.getdata(root/'wide.fz'),reference)
        before = (root/'wide.fz').read_bytes()
        run('process','wide.fz','wide.fits')
        found, meta = fits.getdata(root/'wide.fits',header=True)
        np.testing.assert_array_equal(found,reference)
        assert meta['NSUBREAD'] == 5 and meta['SUBREAD'] and meta['OBJECT'] == 'Science test'
        assert (root/'wide.fz').read_bytes() == before
        # Re-encode 32-bit rows in 16-sample blocks and check both
        # decoders, including the short final block and scaled samples.
        encoder = Rice1(blocksize=16, bytepix=4, tilesize=wide.shape[1])
        with fits.open(root/'wide.fz', disable_image_compression=True) as hdus:
            table = hdus[1]
            at = table.fileinfo()['datLoc']
            for i, row in enumerate(wide):
                tile = np.frombuffer(encoder.encode(row), dtype='u1')
                np.testing.assert_array_equal(encoder.decode(tile),row)
                table.data['COMPRESSED_DATA'][i] = tile
            table.header['ZVAL1'] = 16
            hdus.writeto(root/'blocks32.fz')
        np.testing.assert_array_equal(fits.getdata(root/'blocks32.fz'),reference)
        run('process','blocks32.fz','blocks32.fits')
        np.testing.assert_array_equal(fits.getdata(root/'blocks32.fits'),reference)
        # A seed still needs a block code. Reject truncated and
        # overlapping descriptors as well as a nonzero pad or reserved code.
        for n in range(6):
            bad = bytearray(before)
            size = int.from_bytes(before[at:at+4], 'big')
            start = at+len(wide)*8
            if n < 3:
                bad[at:at+4] = (4, size-1, size+1)[n].to_bytes(4, 'big')
            elif n == 3:
                bad[start+4] |= 27 << 3
            elif n == 4:
                bad[start+size-1] |= 1
            else:
                bad[at+8*(len(wide)-1):at+8*(len(wide)-1)+4] = (2**31-1).to_bytes(4,'big')
            p = root/f'corrupt32-{n}.fz'
            p.write_bytes(bad)
            run('process',p,'bad32.fit',expected=1)
            assert not (root/'bad32.fit').exists()
        # A colliding output must stop a long night before any input
        # reads. The deliberately missing second file proves that order.
        protected = root/'earlier.fits'
        protected.write_bytes(b'earlier result')
        for args in [('stack','mean',protected,files[0],'missing.fits.fz'),
                     ('calibrate','LL','mean',protected,files[0],'missing.fits.fz')]:
            refusal = run(*args, expected=1)
            assert b'Output exists' in refusal.stderr, refusal.stderr
            assert protected.read_bytes() == b'earlier result'
        # Compare mixed storage widths on the same grid over a tile boundary.
        other = rng.integers(-32768,32767,wide.shape,dtype='i2')
        pack('narrow.fz',other)
        run('resume','mean','mixed.bmresume','mix.fits','wide.fz','narrow.fz')
        run('resume','mean','mixed.bmresume','replay.fits','wide.fz','narrow.fz')
        assert (root/'mix.fits').read_bytes() == (root/'replay.fits').read_bytes()
        np.testing.assert_array_equal(fits.getdata(root/'mix.fits'),((reference+other)/2).astype('f4'))
        assert fits.getheader(root/'mix.fits')['BMREADS'] == 'MIXED'
        run('stack','mean','saved32.fits','wide.fz','blocks32.fz')
        assert fits.getheader(root/'saved32.fits')['NSUBREAD'] == 5
        # Exercise 32-bit modular addition, raw blocks and exact BZERO recovery.
        extrema = np.array([[2147483647,-2147483648]*19,
                            [0,-2147483648]*19],dtype='i4')
        pack('wrap.fz',extrema,BSCALE=0.25,BZERO=0.25)
        run('process','wrap.fz','wrap.fits')
        np.testing.assert_array_equal(fits.getdata(root/'wrap.fits'),fits.getdata(root/'wrap.fz').astype('f4'))
        pack('unsigned32.fz',np.array([[0,65535,65536,16777216,2147483648]],dtype='u4'))
        run('process','unsigned32.fz','unsigned32.fits')
        np.testing.assert_array_equal(fits.getdata(root/'unsigned32.fits'),fits.getdata(root/'unsigned32.fz'))
        # The float32 workspace cannot distinguish adjacent integers here.
        for value in (16777217, -16777217, 2147483647):
            name = f'precision-{value}.fz'
            pack(name,np.full((2,33),value,dtype='i4'))
            rejected = run('process',name,'lost.fits',expected=1)
            assert b'precision' in rejected.stderr and not (root/'lost.fits').exists()

        for label, updates in [
                ('defaults32',{'ZNAME1':None,'ZVAL1':None,'ZNAME2':None,'ZVAL2':None}),
                ('defaultBytes',{'ZNAME2':None,'ZVAL2':None}),
                ('reorder32',{'ZNAME1':'BYTEPIX','ZVAL1':4,'ZNAME2':'BLOCKSIZE','ZVAL2':32}),
                ('wrongBytes',{'ZVAL2':2}), ('badDepth',{'ZBITPIX':-32}),
                ('orphan',{'ZNAME1':None,'ZVAL1':None}), ('duplicateBlock',{'ZNAME2':'BLOCKSIZE','ZVAL2':16})]:
            with fits.open(root/'wide.fz',disable_image_compression=True) as hdus:
                for key, val in updates.items():
                    if val is None:
                        del hdus[1].header[key]
                    else:
                        hdus[1].header[key] = val
                hdus.writeto(root/(label+'.fz'))
            good = label in ('defaults32','defaultBytes','reorder32')
            run('process',label+'.fz',label+'.fits',expected=0 if good else 1)
            if good:
                np.testing.assert_array_equal(fits.getdata(root/(label+'.fits')),reference)
            else:
                assert not (root/(label+'.fits')).exists()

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
