"""BM-126. Check both Astro4J sequences against their original Git blobs."""
import argparse
from datetime import datetime
import hashlib
from pathlib import Path
import struct
import tempfile
import urllib.request

from astropy.io import fits
import numpy as np

from ser_formats import MAGIC, PATTERNS, digest, run, siril_command


REV = '4f0d08c8e61a9146ce06a3f8ea99a8dcd3ffc447'
BASE = f'https://raw.githubusercontent.com/melix/astro4j/{REV}/jserfile/src/testFixtures/resources/'
CLIPS = [('Jup_200415_204534_R_F0001-0300.ser', 30720978, 'aa1b168ad6c0a881b6d15d4bbcbf5cfb5d949e89'),
         ('Mars_150414_002445_OSC_F0001-0500.ser', 28161178, '72d574b0f96c65c78cbb29b365827a8eb45bd2dc')]


def source(folder, clip, fetch=False):
    name, size, oid = clip
    p = folder/name
    if not p.exists() and fetch:
        with urllib.request.urlopen(BASE+name, timeout=150) as response:
            data = response.read(size+1)
    else:
        data = p.read_bytes()
    assert len(data) == size and data[:14] == MAGIC
    assert hashlib.sha1(f'blob {size}\0'.encode()+data).hexdigest() == oid
    if not p.exists():
        with p.open('xb') as dest:
            dest.write(data)
        p.chmod(0o400)
    assert p.read_bytes() == data
    print(name, digest(p), struct.unpack_from('<6I', data, 18), flush=True)
    return p, data


def stamp(t):
    if t == 0:
        return None
    day, elapsed = divmod(int(t), 864000000000)
    seconds, fraction = divmod(elapsed, 10000000)
    hour, rest = divmod(seconds, 3600)
    minute, second = divmod(rest, 60)
    date = datetime.fromordinal(day+1).date()
    return f'{date}T{hour:02}:{minute:02}:{second:02}.{fraction:07}'


def check(cli, siril, folder, data):
    color, big, w, h, depth, n = struct.unpack_from('<6I', data, 18)
    assert color in (0, *PATTERNS, 100, 101) and 0 < depth <= 16 and big in (0, 1)
    channels = 3 if color >= 100 else 1
    dtype = 'u1' if depth <= 8 else ('>u2' if big else '<u2')
    words = n*h*w*channels
    pixels = np.frombuffer(data, dtype, words, 178).reshape(n, h, w, channels)
    if channels == 1:
        pixels = pixels[..., 0]
    else:
        if color == 101:
            pixels = pixels[..., ::-1]
        pixels = pixels.transpose(0, 3, 1, 2)
    tail = data[178+pixels.nbytes:]
    assert len(tail) in (0, 8*n), len(tail)
    times = list(map(stamp, np.frombuffer(tail, '<u8'))) if tail else [None]*n
    video = folder/'capture.ser'
    video.write_bytes(data)
    # Siril 1.4.6 requests write access even for a stack. Give it only this
    # disposable copy, verify its bytes, then exercise a read-only source.
    video.chmod(0o600)
    siril_command(siril, folder, 'stack capture mean none -nonorm -out=reference')
    assert video.read_bytes() == data
    video.chmod(0o400)
    phase = PATTERNS.get(color)
    for i, current in enumerate(pixels):
        path = folder/f'{i}.fit'
        run(folder, cli, 'frame', video, str(i), path)
        image, header = fits.getdata(path, header=True)
        assert header.get('ROWORDER') == 'TOP-DOWN' and header.get('BAYERPAT') == phase
        assert header.get('DATE-OBS') == times[i]
        np.testing.assert_array_equal(image, current)
        path.unlink()
    path = folder/'mean.fit'
    run(folder, cli, 'stack', 'mean', path, '--ser', video, '0', str(n))
    mean, header = fits.getdata(path, header=True)
    truth = pixels.mean(axis=0).astype('f4')
    assert header.get('BAYERPAT') == phase
    np.testing.assert_array_equal(mean, truth)
    before = digest(path)
    run(folder, cli, 'frame', video, str(n), path, '--force', error=True)
    assert before == digest(path) and video.read_bytes() == data
    print('exact', n, 'frames', words, 'words', phase, 'times', sum(t is not None for t in times),
          'mean', before, flush=True)
    # A SER starts top left. Siril reads the first FITS row as the bottom.
    other, h = fits.getdata(folder/'reference.fit', header=True)
    other = other[..., ::-1, :]
    assert other.shape == mean.shape and np.isfinite(other).all()
    error = np.abs(other.astype('f8')-truth)
    print('Siril FITS order reversed, raw units', str(other.dtype), h.get('BAYERPAT'),
          'range', (float(other.min()), float(other.max())), 'zero samples', int((pixels == 0).sum()),
          'absolute error median and max', float(np.median(error)), float(error.max()), flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('folder', type=Path)
    mode = arg.add_mutually_exclusive_group(required=True)
    mode.add_argument('--fetch', action='store_true')
    mode.add_argument('--check', metavar=('BLOODMOON', 'SIRIL'), nargs=2, type=Path)
    a = arg.parse_args()
    root = a.folder.resolve()
    root.mkdir(exist_ok=True)
    for clip in CLIPS:
        src, raw = source(root, clip, a.fetch)
        if a.check:
            app, reference = (p.resolve(strict=True) for p in a.check)
            print('executables', digest(app), digest(reference))
            with tempfile.TemporaryDirectory() as tmp:
                check(app, reference, Path(tmp), raw)
            assert src.read_bytes() == raw
