"""Change only private synthetic FITS during a direct streamed CLI run."""
import argparse
import hashlib
import os
from pathlib import Path
import signal
import struct
import subprocess
import tempfile
import time

from astropy.io import fits
import numpy as np


W, H = 2048, 1536


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def replace_sample(path, sample, value, stamp):
    with path.open('r+b') as f:
        f.seek(2880+4*sample)
        assert f.write(struct.pack('>f', value)) == 4
    os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    after = path.stat()
    for part in ('st_size', 'st_mtime_ns', 'st_ino', 'st_dev'):
        assert getattr(after, part) == getattr(stamp, part), part


def challenge(cli, root, case, previous):
    folder = root/case
    folder.mkdir()
    target = folder/'result.fit'
    inputs = []
    for name, value in zip(['first', 'second', 'dark'], [11., 15., 10.], strict=True):
        path = folder/(name+'.fit')
        fits.writeto(path, np.full((H, W), value, dtype='f4'))
        inputs.append(path)
    before = [sha(f) for f in inputs]
    replace = case in ('prior', 'calibration', 'aligned')
    direct = case in ('stack', 'prior')
    master = case in ('calibration', 'aligned')
    late = case in ('stack', 'calibration')
    changed = inputs[-1 if master else 0]
    original = 10. if master else 11.
    pixel = W*H-13 if late else 7
    stamp = changed.stat()
    prior = b'Independent disposable export'
    cmd = ([cli, 'stack', 'mean', target, *inputs[:2]] if direct else
           [cli, 'calibrate', 'LLD', 'mean', target,
            *(['--track=0,0'] if case == 'aligned' else []), *inputs])
    if replace:
        target.write_bytes(prior)
        cmd.append('--force')
    with subprocess.Popen(cmd, cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        try:
            stop = time.monotonic()+30
            while True:
                assert child.poll() is None and time.monotonic() < stop, case
                stages = list(folder.glob('.blood-tmp-*'))
                if stages and stages[0].stat().st_size >= 2880+4*131072:
                    break
                time.sleep(.0005)
            child.send_signal(signal.SIGSTOP)
            _, status = os.waitpid(child.pid, os.WUNTRACED)
            assert os.WIFSTOPPED(status)
            n = (stages[0].stat().st_size-2880)//4
            assert 0 < n < W*H//2, (case, n)
            replace_sample(changed, pixel, -127., stamp)
            child.send_signal(signal.SIGCONT)
            stdout, stderr = child.communicate(timeout=30)
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()
            replace_sample(changed, pixel, original, stamp)
    assert [sha(f) for f in inputs] == before
    assert not list(folder.glob('.blood-tmp-*'))
    if previous:
        assert child.returncode == 0, (case, child.returncode, stderr[:160])
        print(case, 'prior build published', float(fits.getdata(target).flat[pixel]), 'after', n)
        return
    assert child.returncode == 1 and not stdout, (case, child.returncode, stdout[:160], stderr[:160])
    assert b'changed' in stderr.lower(), (case, stderr[:200])
    assert target.read_bytes() == prior if replace else not target.exists()
    subprocess.run(cmd, check=True, cwd=folder, capture_output=True, timeout=30)
    assert (fits.getdata(target) == (13. if direct else 3.)).all()
    subprocess.run([cli, 'info', target], check=True, cwd=folder, capture_output=True, timeout=30)
    assert not list(folder.glob('.blood-tmp-*'))
    assert [sha(f) for f in inputs] == before
    print(case, 'refused after', n, 'samples, retry and reopen', sha(target))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli', type=Path)
    arg.add_argument('--previous', action='store_true')
    a = arg.parse_args()
    with tempfile.TemporaryDirectory() as td:
        for case in ('stack', 'prior', 'light', 'calibration', 'aligned'):
            challenge(a.cli.resolve(), Path(td), case, a.previous)
