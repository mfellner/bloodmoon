"""Race only scratch FITS from tests/timed.py against the native report path."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import reader
from stack_latency import build
from timed import generate


def set_bytes(path,data,stat):
    with path.open('r+b') as f:
        assert len(data)==stat.st_size
        assert f.write(data)==len(data)
    os.utime(path,ns=(stat.st_atime_ns,stat.st_mtime_ns))
    after=path.stat()
    for key in ['st_size','st_dev','st_ino','st_mtime_ns']:
        assert getattr(after,key)==getattr(stat,key),key


def check(tool,cli,root,kind):
    root.mkdir()
    inputs=generate(root)
    dest=root/'motion.csv'
    dest.write_bytes(b'last good')
    idx=0 if kind=='persistent' else 1
    target=inputs[idx]
    prior=target.stat()
    original=target.read_bytes()
    # Alter one second in a valid UTC start time, never the source size.
    stamp=b'23:59:37.125' if idx==0 else b'23:59:54.500'
    assert original.count(stamp)==1
    altered=original.replace(stamp,stamp.replace(b'37',b'36').replace(b'54',b'55'))
    assert altered!=original
    p=subprocess.Popen([tool,*inputs],cwd=root,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        for tick in ['first','second']:
            end=time.monotonic()+15
            while not (root/('ready-'+tick)).exists():
                assert p.poll() is None and time.monotonic()<end
                time.sleep(.002)
            if tick=='first' and kind!='retry':set_bytes(target,altered,prior)
            if tick=='second' and kind=='transient':set_bytes(target,original,prior)
            (root/('go-'+tick)).touch()
        out,err=p.communicate(timeout=15)
        print(kind,p.returncode,'preserved',dest.read_bytes()==b'last good',flush=True)
        if kind!='retry':
            assert p.returncode==2 and dest.read_bytes()==b'last good',(kind,p.returncode,err[:128])
        else:
            assert p.returncode==0,(kind,p.returncode,err[:128])
            expected=subprocess.check_output([cli,'registration','--track-utc=12,-6,35,70',*inputs],cwd=root,timeout=30)
            assert dest.read_bytes()==expected
        assert not list(root.glob('.blood-tmp-*'))
    finally:
        if p.poll() is None:
            p.terminate()
            p.wait(timeout=10)
        set_bytes(target,original,prior)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)
        build(root/'tool',reader.ROOT,False,'report_guard.blood.in')
        for k in ['persistent','transient','retry']:
            check(root/'tool/sample',Path(sys.argv[1]).resolve(),root/k,k)
