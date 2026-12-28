"""Stop a live CLI job between tiles and check changes to its checkpoint."""
import argparse
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time

import reader
from stack_latency import digest


def interrupt(command,path):
    first=path.with_name(path.name+'.tile.0')
    p=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=path.parent)
    try:
        start=time.monotonic()
        while not first.exists():
            if p.poll() is not None or time.monotonic()-start>40:
                raise RuntimeError('No initial tile')
            time.sleep(.001)
        p.send_signal(signal.SIGSTOP)
        _,status=os.waitpid(p.pid,os.WUNTRACED)
        assert os.WIFSTOPPED(status)
        return p
    except BaseException:
        if p.poll() is None:
            p.kill()
            p.wait(timeout=10)
        raise


def change(cli,inputs,case,expected):
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)
        cp=root/'night.bmresume'
        output=root/'result.fit'
        command=[cli,'resume','mean',cp,output,*inputs]
        p=interrupt(command,cp)
        try:
            manifest=cp.read_bytes()
            tiles={k:digest(k) for k in root.glob('*.tile.*')}
            assert tiles and not output.exists()
            if case=='changed':
                conflict=root/'night.bmresume.changed'
                conflict.write_bytes(b'other job')
            elif case=='removed':
                conflict=cp
                cp.unlink()
            elif case=='replaced':
                conflict=cp
                stamp=cp.stat().st_mtime_ns
                cp.write_bytes(manifest[:-1]+b'!')
                os.utime(cp,ns=(stamp,stamp))
            elif case=='substituted':
                conflict=cp
                copy=root/'other'
                copy.write_bytes(manifest)
                cp.unlink()
                cp.symlink_to(copy)
            else:
                raise ValueError(case)
            prior=conflict.read_bytes() if conflict.exists() else None
            p.send_signal(signal.SIGCONT)
            _,err=p.communicate(timeout=90)
            print(case,'initial tiles',len(tiles),'exit',p.returncode,'result',output.exists(),flush=True)
            assert p.returncode==1 and not output.exists(),err[:180]
            assert (conflict.read_bytes() if conflict.exists() else None)==prior
            assert all(digest(k)==v for k,v in tiles.items())
            if case=='changed':
                conflict.unlink()
            else:
                if case=='substituted':
                    assert cp.is_symlink() and copy.read_bytes()==manifest
                cp.unlink(missing_ok=True)
                cp.write_bytes(manifest)
            subprocess.run(command,cwd=root,check=True,timeout=90)
            assert digest(output)==expected
            assert all(digest(k)==v for k,v in tiles.items())
            assert not list(root.glob('.blood-tmp-*'))
        finally:
            if p.poll() is None:
                p.kill()
                p.wait(timeout=10)



def during_export(cli,inputs,expected):
    # A complete checkpoint only needs to stage the final FITS on replay.
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)
        cp=root/'night.bmresume'
        output=root/'result.fit'
        command=[cli,'resume','mean',cp,output,*inputs]
        subprocess.run(command,cwd=root,check=True,timeout=90)
        assert digest(output)==expected
        output.unlink()
        p=subprocess.Popen(command,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            start=time.monotonic()
            while True:
                assert p.poll() is None and time.monotonic()-start<90
                if any(k.startswith('.blood-tmp-') for k in os.listdir(root)):
                    break
                time.sleep(.001)
            p.send_signal(signal.SIGSTOP)
            _,status=os.waitpid(p.pid,os.WUNTRACED)
            assert os.WIFSTOPPED(status) and not output.exists()
            marker=root/'night.bmresume.changed'
            marker.write_bytes(b'other job')
            p.send_signal(signal.SIGCONT)
            _,err=p.communicate(timeout=90)
            print('Quarantine during final FITS write','exit',p.returncode,'result',output.exists())
            assert p.returncode==1 and not output.exists(),err[:180]
            assert marker.read_bytes()==b'other job' and not list(root.glob('.blood-tmp-*'))
            marker.unlink()
            subprocess.run(command,cwd=root,check=True,timeout=90)
            assert digest(output)==expected
        finally:
            if p.poll() is None:
                p.kill()
                p.wait(timeout=10)


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('raw',type=Path)
    arg.add_argument('--cases',nargs='+',default=['changed','removed','replaced','substituted','export'])
    args=arg.parse_args()
    inputs=reader.verify(args.raw.resolve())[:2]
    cli=args.cli.resolve()
    with tempfile.TemporaryDirectory() as work:
        ref=Path(work)/'reference.fit'
        subprocess.run([cli,'stack','mean',ref,*inputs],check=True,timeout=90)
        expected=digest(ref)
    print('Fresh SHA-256',expected)
    try:
        for case in args.cases:
            if case=='export':
                during_export(cli,inputs,expected)
            else:
                change(cli,inputs,case,expected)
    finally:
        assert inputs==reader.verify(args.raw.resolve())[:2]


if __name__=='__main__':
    main()
