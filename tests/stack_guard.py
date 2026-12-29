"""Race only scratch FITS against a tiled, uncheckpointed Mac stack."""
import argparse
from pathlib import Path
import subprocess
import tempfile
import time

from astropy.io import fits
import numpy as np

import reader
from stack_latency import build
from stream_inputs import replace_sample, sha


def check(tool, cli, root, kind, before):
    root.mkdir()
    inputs = []
    height = 1100 if 'large' in kind else 768
    if height > 768:
        (root/'large').touch()
    values = [11., 15., 13., 10.]
    for index, value in enumerate(values):
        path = root/f'{index}.fit'
        fits.writeto(path, np.full((height, 1024), value, dtype='f4'))
        inputs.append(path)
    digests = [sha(f) for f in inputs]
    expected = root/'expected.fit'
    subprocess.run([cli, 'calibrate', 'LLLD', 'mean', expected, inputs[2],
                    inputs[0], inputs[1], inputs[3]], cwd=root, check=True, timeout=30)
    assert np.all(fits.getdata(expected) == 3)
    dark = kind.endswith('dark')
    transient = kind.startswith('transient')
    change = not kind.endswith('control')
    if kind.startswith('queued'):
        (root/'queued').touch()
    idx = 3 if dark else 0
    target = inputs[idx]
    prior = target.stat()
    sample = (131072 if transient else 0)+3
    p = subprocess.Popen([tool, *inputs], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for tick in ['first', 'second', 'restore']:
            end = time.monotonic()+15
            while not (root/('ready-'+tick)).exists():
                if p.poll() is not None or time.monotonic() >= end:
                    if p.poll() is not None:
                        print(p.communicate()[1][:160])
                    raise AssertionError((tick, kind, p.returncode))
                time.sleep(.002)
            if change and tick == 'first':
                replace_sample(target, sample, -127. if dark else -49., prior)
            if change and tick == ('second' if transient else 'restore'):
                replace_sample(target, sample, values[idx], prior)
            (root/('go-'+tick)).touch()
        out, err = p.communicate(timeout=15)
        assert [sha(f) for f in inputs] == digests
        result = root/'result.fit'
        assert p.returncode in (0, 2) and result.exists(), (kind, p.returncode, err[:160])
        pixel = fits.getdata(result).flat[sample]
        print(kind, 'refused' if p.returncode else 'accepted', 'saved pixel', pixel, flush=True)
        assert p.returncode == (2 if change and not before else 0)
        if before and transient:
            assert pixel == (140 if dark else -17)
        else:
            assert sha(result) == sha(expected)
        assert not list(root.glob('.blood-tmp-*'))
    finally:
        if p.poll() is None:
            p.terminate()
            p.wait(timeout=10)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli', type=Path)
    arg.add_argument('--previous', type=Path, help='Build the driver against the prior source and demonstrate the failure')
    args = arg.parse_args()
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        build(root/'tool', args.previous or reader.ROOT, False, 'stack_guard.blood.in')
        for k in ['persistent-light', 'persistent-dark', 'transient-light', 'transient-dark', 'control',
                  'queued-light', 'queued-dark', 'queued-control',
                  'queued-large-light', 'queued-large-dark', 'queued-large-control']:
            check(root/'tool/sample', args.cli.resolve(), root/k, k, bool(args.previous))
