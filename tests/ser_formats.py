"""BM-126. Check SER interchange against Siril 1.4.6 and independent references."""
import argparse
from datetime import datetime
import hashlib
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np
from astropy.io import fits

from bayer import reference

PATTERNS = {8: 'RGGB', 9: 'GRBG', 10: 'GBRG', 11: 'BGGR'}
MAGIC = b'LUCAM-RECORDER'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(root, cli, *args, error=False):
    p = subprocess.run([cli, *args], cwd=root, capture_output=True, timeout=30)
    assert p.returncode == int(error), (args[0], args[-1], p.returncode, p.stderr[:150])


def ticks(stamp):
    day = datetime.fromisoformat(stamp)
    return (((day.toordinal()-1)*86400+day.hour*3600+day.minute*60+day.second)*10000000 +
            day.microsecond*10 + int(stamp[-1]))


def independent(cli, root):
    times = ['0001-01-01T00:00:00.0000001', '1900-03-01T00:00:00.0000000',
             '2000-02-29T23:59:59.9999999', '2000-03-01T00:00:00.0000000',
             '2100-03-01T00:00:00.9999999', '9999-12-31T23:59:59.9999999']
    clocks = list(map(ticks, times))
    w, h, n = 17, 12, len(times)
    words = frames = 0
    for color in [0, *PATTERNS, 100, 101]:
        k = 3 if color >= 100 else 1
        for depth, big in [(8, 0), (12, 0), (16, 1)]:
            folder = root/f'case-{color}-{depth}'
            folder.mkdir()
            values = np.arange(n*h*w*k, dtype=np.int64).reshape(n, h, w, k)
            values = (values*1823 + 125) % (1 << depth)
            values[0, 0, 0, 0], values[-1, -1, -1, -1] = 0, (1 << depth)-1
            header = MAGIC + struct.pack('<7I', 0, color, big, w, h, depth, n)
            header = header.ljust(162, b'\0') + struct.pack('<2Q', clocks[0], 0)
            raw = values[..., ::-1] if color == 101 else values
            dtype = 'u1' if depth == 8 else ('>u2' if big else '<u2')
            payload = header + raw.astype(dtype).tobytes() + struct.pack('<6Q', *clocks)
            src = folder/'capture.ser'
            src.write_bytes(payload)
            src.chmod(0o400)
            truth = values.transpose(0, 3, 1, 2) if k == 3 else values[..., 0]
            colors = []
            for i, current in enumerate(truth):
                out = folder/f'{i}.fit'
                run(folder, cli, 'frame', src, str(i), out)
                x, hdr = fits.getdata(out, header=True)
                assert hdr['BITPIX'] == -32 and hdr['ROWORDER'] == 'TOP-DOWN'
                assert hdr.get('BAYERPAT') == PATTERNS.get(color)
                assert hdr['DATE-OBS'] == times[i] and hdr['TIMESYS'] == 'UTC'
                assert 'EXPTIME' not in hdr
                np.testing.assert_array_equal(x, current)
                if color in PATTERNS:
                    colors.append(reference(current, hdr))
                words += current.size
                frames += 1
            run(folder, cli, 'stack', 'mean', 'mean.fit', '--ser', src, '0', str(n))
            mean, hdr = fits.getdata(folder/'mean.fit', header=True)
            np.testing.assert_array_equal(mean, truth.mean(axis=0).astype('f4'))
            assert hdr.get('BAYERPAT') == PATTERNS.get(color) and 'DATE-OBS' not in hdr
            if colors:
                run(folder, cli, 'process', src, 'rgb.fit', 'debayer=auto')
                np.testing.assert_array_equal(fits.getdata(folder/'rgb.fit'), colors[0])
                run(folder, cli, 'stack', 'mean', 'shift.fit', '--track=0,0', '--ser', src, '0', str(n))
                aligned, hdr = fits.getdata(folder/'shift.fit', header=True)
                assert 'BAYERPAT' not in hdr and aligned.shape == (3, h, w)
                np.testing.assert_array_equal(aligned, np.mean(colors, axis=0, dtype='f8').astype('f4'))
            assert payload == src.read_bytes()
    print('independent frames', frames, 'samples', words, 'exact phase, time, means and resampling')


def refused(cli, root):
    original = (root/'case-8-16/capture.ser').read_bytes()
    tests = [b'X'+original[1:], original[:177], original[:-49], original[:-1], original+b'\0',
             original[:18]+struct.pack('<I', 16)+original[22:],
             original[:22]+struct.pack('<I', 2)+original[26:],
             original[:34]+struct.pack('<I', 17)+original[38:],
             original[:38]+struct.pack('<I', 0)+original[42:],
             original[:-48]+struct.pack('<Q', 3155378976000000000)+original[-40:]]
    target = root/'earlier.fit'
    target.write_bytes(b'prior result')
    for i, broken in enumerate(tests):
        src = root/f'damage-{i}.ser'
        src.write_bytes(broken)
        run(root, cli, 'frame', src, '0', target, '--force', error=True)
        assert target.read_bytes() == b'prior result' and src.read_bytes() == broken
        run(root, cli, 'stack', 'mean', 'new.fit', '--ser', src, '0', '2', error=True)
        assert not (root/'new.fit').exists()
    run(root, cli, 'stack', 'mean', 'new.fit', 'case-8-16/0.fit', 'case-9-16/0.fit', error=True)
    assert not (root/'new.fit').exists()
    print('Rejected', len(tests), 'damaged or unsupported files twice each and one phase mismatch')


def siril_command(siril, root, command):
    script = root/'check.ssf'
    config = root/'check.cfg'
    config.touch(exist_ok=False)
    script.write_text('requires 1.4.6\nsetcpu 1\nset16bits\n'+command+'\n')
    p = subprocess.run([siril, '-d', root, '-i', config, '-s', script], cwd=root,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
    assert p.returncode == 0 and b'Script execution finished successfully' in p.stdout, command


def interchange(cli, siril, root):
    dates = ['2026-04-04T23:59:56.1234000', '2026-04-05T00:00:11.2345000']
    for case in ['raw', 'rgb', 'mono', 'nodate']:
        mono = case != 'rgb'
        raw = case in ('raw', 'nodate')
        color = 10 if raw else (0 if mono else 100)
        shape = (52, 77) if mono else (3, 52, 77)
        inputs = root/(case+'-inputs')
        inputs.mkdir()
        images = [np.arange(np.prod(shape), dtype='u2').reshape(shape)+i*12000 for i in [0, 1]]
        hashes = {}
        for i, image in enumerate(images):
            hdr = fits.Header()
            if raw:
                hdr['BAYERPAT'], hdr['ROWORDER'] = 'RGGB', 'TOP-DOWN'
            if case != 'nodate':
                hdr['DATE-OBS'] = dates[i]
            p = inputs/f'source{i}.fit'
            fits.writeto(p, image, hdr)
            hashes[p] = digest(p)
        siril_command(siril, inputs, 'convert demo -ser -out=.')
        assert all(digest(p) == old for p, old in hashes.items())
        capture = inputs/'demo.ser'
        buf = capture.read_bytes()
        assert buf.startswith(MAGIC)
        assert struct.unpack_from('<7I', buf, 14)[1:] == (color, 0, 77, 52, 16, 2)
        assert len(buf) == 178+2*images[0].nbytes+(0 if case == 'nodate' else 16)
        trial = root/(case+'-trial')
        trial.mkdir()
        src = trial/capture.name
        src.write_bytes(buf)
        siril_command(siril, trial, 'stack demo mean none -nonorm -out=reference')
        for i in [0, 1]:
            run(trial, cli, 'frame', src, str(i), f'out{i}.fit')
            samples, hdr = fits.getdata(trial/f'out{i}.fit', header=True)
            np.testing.assert_array_equal(samples, images[i][..., ::-1, :])
            assert hdr.get('BAYERPAT') == PATTERNS.get(color)
            assert hdr.get('DATE-OBS') == (None if case == 'nodate' else dates[i])
        run(trial, cli, 'stack', 'mean', 'output.fit', '--ser', src, '0', '2')
        result = fits.getdata(trial/'output.fit')[..., ::-1, :]
        np.testing.assert_array_equal(result, np.mean(images, axis=0))
        other = fits.getdata(trial/'reference.fit')
        # In this controlled pair, Siril leaves out the single zero-valued word.
        delta = other-result
        assert np.count_nonzero(delta) == 1 and delta.flat[0] == 6000
        assert src.read_bytes() == capture.read_bytes() == buf
        print(case, 'Siril to SER', digest(src), 'mean', result.size,
              'one difference at input zero', int(other.flat[0]), int(result.flat[0]))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli', type=Path)
    arg.add_argument('siril', type=Path)
    a = arg.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        app = a.cli.resolve(strict=True)
        print('CLI', digest(app), 'Siril', digest(a.siril), flush=True)
        independent(app, folder)
        refused(app, folder)
        interchange(app, a.siril.resolve(strict=True), folder)
