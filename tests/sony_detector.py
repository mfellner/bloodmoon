"""Audit the two preselected ILCE-7M3 exposures. Keep camera metadata private."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np
from astropy.io import fits
import rawpy


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def metadata(path):
    base = ['Make', 'Model', 'ISO', 'DateTimeOriginal', 'ExposureTime', 'IFD0:Orientation']
    raw = ['StripOffsets', 'StripByteCounts', 'DefaultCropOrigin', 'DefaultCropSize',
           'CFAPattern2', 'BlackLevel', 'WhiteLevel', 'Compression', 'BitsPerSample',
           'ImageWidth', 'ImageHeight', 'SamplesPerPixel', 'RowsPerStrip']
    args = ['-'+a for a in base]+['-SubIFD:'+a for a in raw]
    return json.loads(subprocess.check_output(['exiftool', '-n', '-json', *args, path]))[0]


def check_output(path, source, tag):
    detector, h = fits.getdata(path, header=True)
    assert h['BITPIX'] == -32 and h['NAXIS'] == 2 and np.isfinite(detector).all()
    assert h['BAYERPAT'] == 'RGGB' and h['INSTRUME'] == tag['Model'] == 'ILCE-7M3'
    assert h['DATE-LOC'] == tag['DateTimeOriginal'] and 'DATE-OBS' not in h
    assert h['ISOSPEED'] == tag['ISO'] and h['BMORIENT'] == tag['Orientation']
    assert abs(float(h['EXPTIME'])-float(tag['ExposureTime'])) <= 1e-10
    assert h['TRIMSEC'] == '[13:6012,13:4012]'
    assert tag['Make'] == 'SONY' and tag['CFAPattern2'] == '0 1 1 2'
    assert tag['DefaultCropOrigin'] == '12 12' and tag['DefaultCropSize'] == '6000 4000'
    assert tag['Compression'] == tag['SamplesPerPixel'] == 1 and tag['BitsPerSample'] == 14
    assert tag['RowsPerStrip'] == tag['ImageHeight'] == 4024 and tag['ImageWidth'] == 6048
    assert source.stat().st_size == tag['StripOffsets']+tag['StripByteCounts']
    assert tag['StripByteCounts'] == 4024*6048*2
    words = np.memmap(source, dtype='<u2', mode='r', shape=(4024, 6048), offset=tag['StripOffsets'])
    assert np.array_equal(detector, words)
    with rawpy.imread(str(source)) as raw:
        pattern = ''.join(chr(raw.color_desc[k]) for k in raw.raw_pattern.ravel())
        assert pattern == h['BAYERPAT']
        assert raw.white_level == h['WHITELEV'] == tag['WhiteLevel'] == 16383
        black = list(map(int, tag['BlackLevel'].split()))
        assert list(raw.black_level_per_channel) == black == [h['BLACKLEV']]*4
        assert np.array_equal(raw.raw_image, detector)
        assert raw.raw_image_visible.shape == (4024, 6024)
        assert np.array_equal(raw.raw_image_visible, detector[:, :6024])
    return detector[12:4012, 12:6012].copy()


def damage(data):
    def get(offset, key):
        n = struct.unpack_from('<H', data, offset)[0]
        matches = [p for p in range(offset+2, offset+2+n*12, 12)
                   if struct.unpack_from('<H', data, p)[0] == key]
        assert len(matches) == 1
        return matches[0]
    def u32(offset):
        return struct.unpack_from('<I', data, offset)[0]
    root = u32(4)
    raw = u32(get(root, 330)+8)
    # Mutations affect disposable in-memory data, never the originals.
    yield 'orientation', get(root, 274)+8, b'\x00\x00'
    yield 'compression', get(raw, 259)+8, b'\x07'
    yield 'packed-depth', get(raw, 258)+8, b'\x0c'
    yield 'multiple-strips', get(raw, 273)+4, b'\x02'
    yield 'mosaic', get(raw, 0x828e)+8, b'\x02'
    yield 'nonuniform-black', u32(get(raw, 0x7310)+8), b'\x01'
    yield 'ambiguous-thumbnail', get(raw, 0x7001), struct.pack('<H', 330)
    yield 'tiled', get(raw, 0x7001), struct.pack('<H', 324)
    yield 'phase-conflict', get(raw, 0x7001), struct.pack('<H', 0x828e)
    yield 'wrong-byte-count', get(raw, 279)+8, struct.pack('<I', 4)
    yield 'crop', u32(get(raw, 0xc61f)+8), struct.pack('<I', 6048)
    # A pointer into a JPEG can still produce a valid in-bounds origin.
    # Alter only disposable bytes and restore them before the next case.
    ptr = get(raw, 0xc61f)+8
    jpg = u32(get(root, 513)+8)+64
    assert u32(ptr)+8 < jpg and u32(get(root, 514)+8) > 80
    before = bytes(data[jpg:jpg+8])
    data[jpg:jpg+8] = struct.pack('<II', 10, 10)
    try:
        yield 'origin-in-preview', ptr, struct.pack('<I', jpg)
        exif = u32(get(root, 34665)+8)
        duration = get(exif, 33434)+8
        clock = get(exif, 36867)+8
        yield 'duration-in-preview', duration, struct.pack('<I', jpg)
        yield 'clock-in-preview', clock, struct.pack('<I', jpg)
        yield 'duration-in-clock', duration, struct.pack('<I', u32(clock))
    finally:
        data[jpg:jpg+8] = before
    yield 'overlapping-crops', get(raw, 0xc620)+8, struct.pack('<I', u32(ptr))
    yield 'oversize', get(raw, 256)+8, struct.pack('<H', 65535)
    yield 'last-word', len(data)-1, b'\xff'


def audit(cli, source, repeat, sha, dest):
    assert source.resolve() != repeat.resolve()
    assert digest(source) == digest(repeat) == sha
    dest.mkdir()
    tag = metadata(source)
    master = dest/'detector.fit'
    def run(*args, expected=0):
        proc = subprocess.run([cli, *args], cwd=dest, capture_output=True, timeout=180)
        assert proc.returncode == expected, (args[0], proc.returncode)
        return proc.stdout
    run('info', source)
    run('process', source, master)
    reference = check_output(master, source, tag)
    expected = digest(master)
    run('process', source, master, expected=1)
    assert digest(master) == expected
    run('info', master)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        tmp = Path(tmp)
        run('process', master, tmp/'back.fit')
        assert digest(tmp/'back.fit') == expected
        for i, original in enumerate([source, master]):
            crop = tmp/f'crop-{i}.fit'
            run('process', original, crop, 'trimsec')
            plane, header = fits.getdata(crop, header=True)
            assert np.array_equal(plane, reference) and header['BAYERPAT'] == 'RGGB'
        assert digest(tmp/'crop-0.fit') == digest(tmp/'crop-1.fit')
        copy = bytearray(source.read_bytes())
        broken = tmp/'bad.arw'
        count = 0
        for name, pos, payload in damage(copy):
            old = copy[pos:pos+len(payload)]
            assert old != payload and len(old) == len(payload), name
            copy[pos:pos+len(payload)] = payload
            broken.write_bytes(copy)
            fail = tmp/f'{name}.fit'
            run('process', broken, fail, expected=1)
            assert not fail.exists()
            copy[pos:pos+len(payload)] = old
            count += 1
        assert hashlib.sha256(copy).hexdigest() == sha
        broken.write_bytes(copy[:-1])
        run('process', broken, tmp/'truncated.fit', expected=1)
        assert not (tmp/'truncated.fit').exists()
    assert digest(source) == digest(repeat) == sha and digest(master) == expected
    versions = dict(rawpy=rawpy.__version__, libraw=rawpy.libraw_version,
                    exiftool=subprocess.check_output(['exiftool','-ver'], text=True).strip())
    result = dict(cli=digest(cli), input=sha, size=source.stat().st_size, output=expected,
                  samples=6048*4024, visible=6024*4024, cropped=6000*4000,
                  refused=count+1, collision=True, versions=versions)
    with (dest/'check.json').open('x') as out:
        json.dump(result, out, indent=2)
        out.write('\n')
    print(result)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for name in ('cli','source','repeat','dest'):
        arg.add_argument(name, type=Path)
    arg.add_argument('sha')
    a = arg.parse_args()
    audit(a.cli.resolve(), a.source.resolve(), a.repeat.resolve(), a.sha, a.dest.resolve())
