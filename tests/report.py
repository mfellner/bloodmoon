"""Verify asynchronous Mac reports and exercise real sidecar publication races."""
import argparse
from collections import defaultdict
import fcntl
import os
from pathlib import Path
import subprocess
import tempfile
import time

import reader
from stack_latency import build, digest


def report(tool, cli, mode, paths, roles=None):
    with tempfile.TemporaryDirectory() as work:
        cmd=[tool,mode,*([roles] if roles else []),*paths,'--headless-render','view.png','--frames','1000']
        p=subprocess.run(cmd,cwd=work,capture_output=True,text=True,timeout=60)
        if p.returncode:
            raise RuntimeError([mode,p.stdout[-200:],p.stderr[:220]])
        times=defaultdict(list)
        for line in p.stdout.splitlines():
            key,_,ns=line.partition(',')
            if ns.isdecimal():
                times[key].append(int(ns)/1e6)
        for key in ('Submit','Paint','Cancel','Stopped','Total'):
            print(mode,key,len(times[key]),'max',round(max(times[key]),3),'ms')
        assert len(times['Submit'])==2 and len(times['Cancel'])==len(times['Stopped'])==1
        assert max(times['Submit']+times['Paint'])<=100
        assert max(times['Cancel']+times['Stopped'])<=500
        options=['similarity','--roles='+roles] if roles else [mode]
        expected=subprocess.check_output([cli,'registration',*options,*paths],timeout=45)
        csv=Path(work)/'alignment.csv'
        assert csv.read_bytes()==expected
        print('CSV matches CLI',mode,digest(csv))
        return expected


def conflict(tool,cli,mode,paths,case,expected,base=None):
    with tempfile.TemporaryDirectory(dir=base) as directory:
        root=Path(directory)
        dest=root/('list.bmoon' if mode=='session' else 'alignment.csv')
        if case in ('prior','edit','replaced','removed','locked','race-existing'):
            dest.write_bytes(b'old!')
            stamp=dest.stat().st_mtime_ns
        count=4 if case.startswith('race') else 1
        jobs=[]
        locked=None
        try:
            for i in range(count):
                jobs.append(subprocess.Popen([tool,mode,str(i),*paths],cwd=root,stdout=subprocess.PIPE,stderr=subprocess.PIPE))
            start=time.monotonic()
            while len(list(root.glob('ready-*')))<count:
                for p in jobs:
                    if p.poll() is not None:
                        raise RuntimeError([mode,case,p.returncode,p.stderr.read(180)])
                assert time.monotonic()-start<12
                time.sleep(.005)
            if case in ('new','edit','replaced'):
                if case=='replaced':
                    other=root/'different'
                    other.write_bytes(b'old!')
                    other.replace(dest)
                else:
                    dest.write_bytes(b'edit')
                if case!='new':
                    os.utime(dest,ns=(stamp,stamp))
                    assert dest.stat().st_mtime_ns==stamp
            elif case=='locked':
                locked=dest.open('rb')
                fcntl.flock(locked,fcntl.LOCK_EX | fcntl.LOCK_NB)
            elif case=='removed':
                dest.unlink()
            elif case=='broken-link':
                dest.symlink_to('absent')
            (root/'go').touch()
            codes=sorted(p.wait(timeout=45) for p in jobs)
            print(mode,case,codes)
            if case in ('race','race-existing','prior'):
                assert codes==[0]+[2]*(count-1)
                if mode=='overlap':
                    winner=next(i for i,p in enumerate(jobs) if p.returncode==0)
                    assert dest.read_bytes()==str(winner).encode()*16777216
                elif mode=='csv':
                    assert dest.read_bytes()==expected
                else:
                    p=subprocess.run([cli,'session','verify',dest,*reversed(paths)],cwd=root,capture_output=True)
                    assert p.returncode==0
            else:
                assert codes==[2]
                if case=='broken-link':
                    assert dest.is_symlink() and not dest.exists()
                elif case=='removed':
                    assert not dest.exists()
                else:
                    assert dest.read_bytes()==(b'old!' if case in ('replaced','locked') else b'edit')
            assert not list(root.glob('.blood-tmp-*'))
        finally:
            if locked is not None:
                locked.close()
            for p in jobs:
                if p.poll() is None:
                    p.terminate()
                    p.wait(timeout=10)


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('lco',type=Path)
    arg.add_argument('pairs',type=Path)
    arg.add_argument('--holomon',type=Path)
    a=arg.parse_args()
    cli=a.cli.resolve()
    inputs=reader.verify(a.lco.resolve())[:2]
    hst=[a.pairs.resolve()/'development'/k/'input.fit' for k in ('ibcj01ttq','ibcj04jdq')]
    before=list(map(digest,hst))
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)/'sample'
        build(root,reader.ROOT,False,'report.blood.in')
        tool=root/'sample'
        if a.holomon:
            from registered_nights import sources
            groups=sources('holomon',a.holomon.resolve())
            # Interleave a calibration with the selected lights, preserving
            # the light order and testing the ambiguous exposure too.
            files=[('L',groups['L'][0])]
            files.extend((k,p) for k,v in groups.items() if k!='L' for p in v)
            files.extend(('L',p) for p in groups['L'][1:])
            assert len(files)==368
            body=report(tool,cli,'corrected',[p for _,p in files],''.join(k for k,_ in files))
            lines=body.decode().splitlines()
            assert len(lines)==354 and lines[178].startswith('178,unmatched,')
            assert sum(',unmatched,' in s for s in lines)==1
        conflict(tool,cli,'overlap',hst,'race-existing',None)
        report(tool,cli,'shift',inputs)
        expected=report(tool,cli,'field',hst)
        for mode in ('csv','session'):
            for case in ('new','edit','replaced','removed','broken-link','locked','prior','race','race-existing'):
                conflict(tool,cli,mode,hst,case,expected)
    assert before==list(map(digest,hst)) and reader.verify(a.lco.resolve())[:2]==inputs


if __name__=='__main__':
    main()
