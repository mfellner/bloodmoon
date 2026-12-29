"""Check DSLR ISO grouping, one-based refusal, checkpoint safety and retry."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from astropy.io import fits


def frame(root, name, role, iso, values, n=1):
    card = fits.Header({'IMAGETYP': role, 'INSTRUME': 'Test camera', 'EXPTIME': 300.,
                        'OBJECT': 'Synthetic', 'DATE-OBS': '2026-01-03T02:03:04',
                        'NSUBREAD': n, 'SUBREAD': n > 1})
    if iso is not None:
        card['ISOSPEED'] = iso
    if name == 'duplicate':
        card.append(('ISOSPEED', iso))
    path = root/(name+'.fit')
    fits.writeto(path, np.tile(values, (64, 48)).astype('f4'), card)
    return path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(cli, root, prior):
    a = frame(root, 'first', 'Light', 1600, [11, 4])
    b = frame(root, 'second', 'Light', '1600', [15, 8])
    dark = frame(root, 'dark', 'Dark', 1600., [10, 9])
    wrong = frame(root, 'wrong', 'Dark', 200, [10, 9])
    flat = frame(root, 'flat', 'Flat', 200, [3, 9])
    bias = frame(root, 'bias', 'Bias', 200, [1, 3])
    high = frame(root, 'high', 'Bias', 1600, [1, 3])
    summed = frame(root, 'summed', 'Dark', 1600, [11, 12], 2)
    duplicate = frame(root, 'duplicate', 'Dark', 1600, [10, 9])
    unknown = frame(root, 'unknown', 'Dark', None, [10, 9])
    samples = [frame(root, 'invalid'+str(i), 'Dark', value, [10, 9])
               for i, value in enumerate([0, -3, 1600.5, 'private', "16'00", ''])]
    originals = {p: sha(p) for p in root.iterdir()}
    cp = root/'night.bmresume'
    out = root/'master.fit'
    run = lambda cmd: subprocess.run(cmd, capture_output=True, timeout=30, cwd=root)
    good = [a, b, dark, flat, bias]
    bad = [a, b, wrong, flat, bias]
    if prior:
        old = root/'prior.fit'
        p = run([prior, 'calibrate', 'LLDFB', 'mean', old, *bad])
        assert p.returncode == 0 and old.is_file()
        print('Previous build accepted mismatched dark')

    def guard(roles, files, index):
        for cmd in ([cli, 'calibrate', roles, 'mean', root/'refused.fit', '--checkpoint='+str(cp)],
                    [cli, 'registration', 'similarity', '--roles='+roles]):
            before = {p: sha(p) for p in root.iterdir() if p.is_file()}
            p = run([*cmd, *files])
            assert p.returncode == 1, (cmd[1], roles, p.returncode)
            assert ('Input '+str(index)+' ').encode() in p.stderr and b'ISOSPEED' in p.stderr, p.stderr[:240]
            assert b'private' not in p.stderr and not p.stdout
            if files[index-1] in (bias, wrong):
                assert b'ISO 200 differs from 1600.' in p.stderr
            if files[index-1] == high:
                assert b'ISO 1600 differs from 200.' in p.stderr
            assert {p: sha(p) for p in root.iterdir() if p.is_file()} == before

    guard('LLDFB', bad, 3)
    assert not cp.exists()
    p = run([cli, 'calibrate', 'LLDFB', 'mean', out, '--checkpoint='+str(cp), *good])
    p.check_returncode()
    expected = np.tile([6., -2.], (64, 48))
    np.testing.assert_array_equal(fits.getdata(out), expected)
    assert cp.is_file()
    guard('LLDFB', bad, 3)
    guard('DLLFB', [wrong, a, b, flat, bias], 1)
    guard('LLDFB', [a, b, dark, flat, high], 5)
    guard('LLDB', [a, b, summed, bias], 4)
    guard('LLBB', [a, b, high, bias], 4)
    guard('LLB', [a, b, bias], 3)
    for f in [duplicate, *samples]:
        guard('LLD', [a, b, f], 3)
    for i, files in enumerate((good, [a, b, unknown, flat, bias])):
        path = root/f'again{i}.fit'
        args = [] if i else ['--checkpoint='+str(cp)]
        run([cli, 'calibrate', 'LLDFB', 'mean', path, *args, *files]).check_returncode()
        assert sha(path) == sha(out)
        run([cli, 'info', path]).check_returncode()
    assert {p: sha(p) for p in originals} == originals
    print('ISO refused before write, retry, saved checkpoint, reopen and unknown ISO', sha(out))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli', type=Path)
    arg.add_argument('--keep', type=Path)
    arg.add_argument('--prior', type=Path)
    args = arg.parse_args()
    prior = args.prior.resolve() if args.prior else None
    if args.keep:
        args.keep.mkdir()
        verify(args.cli.resolve(), args.keep.resolve(), prior)
    else:
        with tempfile.TemporaryDirectory() as d:
            verify(args.cli.resolve(), Path(d), prior)
