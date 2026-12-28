"""Exercise the headless session commands without an image library or user files."""
from pathlib import Path
import json
import os
import struct
import subprocess
import sys
import tempfile


def frame(level):
    header = ''.join(f'{key:<8}= {value:>20}'.ljust(80) for key, value in [
        ('SIMPLE', 'T'), ('BITPIX', -32), ('NAXIS', 2), ('NAXIS1', 4), ('NAXIS2', 4)])
    data = struct.pack('>16f', *(level+i for i in range(16)))
    return (header+'END').ljust(2880).encode('ascii') + data.ljust(2880, b'\0')


def main(cli):
    if not __debug__:
        raise RuntimeError('Enable assertions for this test')
    cli = Path(cli).resolve()
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)

        def run(*args, expected=0):
            p = subprocess.run([cli, 'session', *args], cwd=root, capture_output=True, timeout=30)
            assert p.returncode == expected, (args[:3], p.returncode, p.stderr)
            assert b'.fit' not in p.stdout and bytes(root) not in p.stdout
            return p.stdout

        files = ['first.fit', 'other light.fit', 'dark.fit', 'bad.fit']
        images = [frame(-2), frame(4), frame(3), b'bad']
        stamp = 1700000000123

        def write(i, data):
            path = root/files[i]
            path.write_bytes(data)
            os.utime(path, ns=(stamp*1000000,)*2)

        for i, data in enumerate(images):
            write(i, data)
        # BLAKE3 1.0.12, generated independently over each complete byte string.
        digests = [
            '9d30b089c3c852de742eb5d006b9567a7c8981400b4f98f58fe1c4ccf006e08c',
            'fb3b46c037f1f4bfc08dfc6add1558ceb709ad9602a8f31f1ae33217ff936f07',
            '21277b3b4c6081ef5920fc892412c42402bfb426496a4e472111daaeaf62213c',
            '485216adbab98d719346a0c6755e88ff5f84bdae31063cd986ce730544374bcf']
        keys = [f'{len(d)}:{stamp}:0:{n}' for n, d in zip(files, images)]
        item = [['Blood Moon 3', 'off', 'mean', '0', '1'], keys, ['on', 'on', 'onD', 'off'],
                ['fit', '4', '.3', '.4', 'auto', '-8', '800', '3'], digests]
        name = 'night.bmoon'
        session = root/name
        session.write_text(json.dumps(item))
        original = session.read_bytes()
        checkpoint = '--checkpoint=tiles.bmresume'
        result = run('verify', name, *reversed(files))
        assert b'4 exposures' in result and b'2 lights' in result
        run('stack', name, 'stack.fit', checkpoint, *reversed(files))
        assert (root/'tiles.bmresume').is_file()
        run('stack', name, 'unsafe.fit', '--checkpointx=tiles.bmresume', *files, expected=1)
        run('stack', name, 'unsafe.fit', '--checkpoint=', *files, expected=1)
        run('stack', name, '--confusing.fit', *files, expected=1)
        run('verify', name, *files[1:], './other light.fit', expected=1)
        (root/'--force').write_bytes(original)
        run('verify', '--force', *files, expected=1)
        product = (root/'stack.fit').read_bytes()
        assert struct.unpack_from('>16f', product, 2880) == (-2.0,)*16
        run('stack', name, 'retry.fit', checkpoint, *files)
        assert (root/'retry.fit').read_bytes() == product
        run('stack', name, 'stack.fit', *files, expected=1)
        run('stack', name, files[0], *files, '--force', expected=1)
        run('stack', name, 'unsafe.png', *files, expected=1)
        for wrong in [files[:-1], files + files[:1], files + ['extra.fit'], files + ['--force']]:
            run('verify', name, *wrong, expected=1)
        for i in [3, 1]:
            write(i, images[i][:-1] + b'x')
            run('verify', name, *files, expected=1)
            run('stack', name, 'unsafe.fit', checkpoint, *files, expected=1)
            write(i, images[i])
        assert original == session.read_bytes()
        assert (root/'stack.fit').read_bytes() == product
        for bad in ['[', ' '*4194305, json.dumps(item[:4]).replace('Moon 3', 'Moon 2'),
                    json.dumps(item).replace('first.fit', '../first.fit')]:
            session.write_text(bad)
            run('verify', name, *files, expected=1)
            run('stack', name, 'unsafe.fit', *files, expected=1)
        session.write_bytes(original)
        run('stack', name, 'clean.fit', *files)
        assert (root/'clean.fit').read_bytes() == product
        assert not list(root.glob('unsafe.*'))
        for path, data in zip(files, images):
            assert (root/path).read_bytes() == data
        # A capture is supplied once even when many frames are listed.
        capture = (b'LUCAM-RECORDER'+struct.pack('<7I', 0, 0, 0, 2, 2, 8, 3)).ljust(178, b'\0') + bytes(range(12))
        digest = '87eb2f216901a99cf4794ed6b4fd88b5a9c8d11854b117480d8918d4e6b5494a'
        ser = root/'clip.ser'
        ser.write_bytes(capture)
        os.utime(ser, ns=(stamp*1000000,)*2)
        session.write_text(json.dumps([['Blood Moon 3', 'off', 'mean', '0', '2'],
            [f'190:{stamp}:{i}:clip.ser' for i in [2, 0, 1]], ['on', 'off', 'on'], item[3], [digest]*3]))
        assert b'3 exposures' in run('verify', name, ser)
        # The sequence flag is a source argument when no alignment was supplied.
        command=[cli,'stack','mean','direct.fit','--ser',ser,'0','3']
        direct=subprocess.run(command,cwd=root,capture_output=True,timeout=30)
        assert direct.returncode==0,direct.stderr
        assert struct.unpack_from('>4f',(root/'direct.fit').read_bytes(),2880)==(4,5,6,7)
        run('stack', name, 'sequence.fit', ser)
        assert struct.unpack_from('>4f', (root/'sequence.fit').read_bytes(), 2880) == (6, 7, 8, 9)
        run('stack', name, 'unsafe.fit', checkpoint, ser, expected=1)
        run('verify', name, ser, ser, expected=1)
        assert not list(root.glob('unsafe.*')) and ser.read_bytes() == capture
        print('Verified V3 replay, exclusions, calibration, refusal, restart and exact linear FITS')


if __name__ == '__main__':
    main(sys.argv[1])
