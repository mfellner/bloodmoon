"""Change an unread sample, wait for the CLI to use it, then restore it.

Only disposable generated images and the test's own child are touched.
"""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time

from astropy.io import fits
import numpy as np

from duration import list_text
from stream_inputs import replace_sample, sha


SHAPE = (2048, 4096)
N = SHAPE[0]*SHAPE[1]
PIXEL = N//2 + 19


def freeze(child, folder, count):
    end = time.monotonic()+30
    while child.poll() is None:
        assert time.monotonic() < end
        # A concurrent checkpoint tile has at most 24 + 4*131072 bytes.
        # Wait for the larger master stage, ignoring tile publications.
        stages = []
        for f in folder.glob('.blood-tmp-*'):
            try:
                if f.stat().st_size >= 2880+4*count:
                    stages.append(f)
            except FileNotFoundError:
                continue
        if not stages:
            time.sleep(.0005)
            continue
        assert len(stages) == 1
        child.send_signal(signal.SIGSTOP)
        _, status = os.waitpid(child.pid, os.WUNTRACED)
        assert os.WIFSTOPPED(status)
        return (stages[0].stat().st_size-2880)//4
    return None


def interrupted(cli, folder, saved, inputs, expected):
    cp = folder/'scratch.bmresume'
    dest = folder/'resumed.fit'
    # The reference is row 3 in the saved list. This order puts its dark
    # first and the excluded entry last. No checkpoint contains source paths.
    order = [inputs[i] for i in [3, 2, 0, 1]]
    cmd = [cli,'session','stack',saved,dest,'--checkpoint='+str(cp),*order]
    with subprocess.Popen(cmd, cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        try:
            n = freeze(child, folder, N//8)
            assert n and n < N//2
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=10)
    assert not dest.exists() and cp.is_file()
    tiles = list(folder.glob(cp.name+'.tile.*'))
    assert 0 < len(tiles) < N//131072
    prior = {p: sha(p) for p in [cp, *tiles, *folder.glob('.blood-tmp-*')]}
    assert any(p.name.startswith('.blood-tmp-') for p in prior)
    for index in (3, 1):
        p = inputs[index]
        st = p.stat()
        if index == 3:
            replace_sample(p, PIXEL, -127., st)
        else:
            p.write_bytes(b'Bad file....')
            assert p.stat().st_size == st.st_size
            os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))
        refused = subprocess.run(cmd, capture_output=True, timeout=30, cwd=folder)
        assert refused.returncode == 1 and not dest.exists()
        assert {k: sha(k) for k in prior} == prior
        if index == 3:
            replace_sample(p, PIXEL, 10., st)
        else:
            p.write_bytes(b'Not an image')
            os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))
    subprocess.run(cmd, capture_output=True, check=True, timeout=30, cwd=folder)
    assert sha(dest) == sha(expected)
    assert {p: sha(p) for p in prior} == prior
    assert set(folder.glob('.blood-tmp-*')) == {p for p in prior if p.name.startswith('.blood-tmp-')}
    print('Interrupted with', len(tiles), 'tiles, changed dark and excluded row refused, retry exact')


def challenge(cli, folder, case, previous):
    folder.mkdir()
    inputs = []
    for stem, value in zip(['first', 'second', 'dark'], [11., 15., 10.], strict=True):
        f = folder/(stem+'.fit')
        fits.writeto(f, np.full(SHAPE, value, dtype='f4'))
        inputs.append(f)
    extra = folder/'excluded.fit'
    extra.write_bytes(b'Not an image')
    inputs.insert(1, extra)
    saved, dest = folder/'night.bmoon', folder/'master.fit'
    saved.write_text(json.dumps(list_text(inputs, ['on','off','on','onD'], 0, 2)))
    dark = case.endswith('dark')
    source = inputs[3 if dark else 0]
    prior = source.stat()
    digests = [sha(f) for f in [saved, *inputs]]
    cmd = [cli,'session','stack',saved,dest,*reversed(inputs)]
    with subprocess.Popen(cmd, cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        try:
            before = freeze(child, folder, 131072)
            assert before and before < N//4
            replace_sample(source, PIXEL, -127., prior)
            child.send_signal(signal.SIGCONT)
            after = freeze(child, folder, PIXEL+1)
            if after is not None:
                assert PIXEL < after < N
            replace_sample(source, PIXEL, 10. if dark else 11., prior)
            if after is not None:
                child.send_signal(signal.SIGCONT)
            stdout, stderr = child.communicate(timeout=30)
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=10)
    assert [sha(f) for f in [saved, *inputs]] == digests
    assert not list(folder.glob('.blood-tmp-*'))
    if previous:
        assert after and child.returncode == 0, (case, after, stderr[:160])
        pixel = fits.getdata(dest).flat[PIXEL]
        print(case, 'prior build published', pixel, 'between samples', before, after, flush=True)
        assert pixel == (140. if dark else -66.)
        return
    assert after is None and child.returncode == 1 and not stdout, (case, stderr[:200])
    assert b'changed' in stderr.lower() and not dest.exists(), (case, stderr[:180])
    subprocess.run(cmd, check=True, cwd=folder, capture_output=True, timeout=30)
    assert np.all(fits.getdata(dest) == 3)
    subprocess.run([cli, 'info', dest], check=True, cwd=folder, capture_output=True, timeout=30)
    assert [sha(f) for f in [saved, *inputs]] == digests
    assert not list(folder.glob('.blood-tmp-*'))
    print(case, 'refused, retry and reopen', sha(dest), flush=True)
    if dark:
        interrupted(cli, folder, saved, inputs, dest)
        assert [sha(f) for f in [saved, *inputs]] == digests


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli', type=Path)
    arg.add_argument('--previous', action='store_true')
    a = arg.parse_args()
    with tempfile.TemporaryDirectory() as work:
        for name in ['session-light', 'session-dark']:
            challenge(a.cli.resolve(), Path(work)/name, name, a.previous)
