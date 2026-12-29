"""Exercise interrupted and out-of-space writes on disposable macOS disk images."""
import argparse
import errno
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time

import reader
from report import conflict
from stack_latency import build, digest

MIB=1024**2


@contextmanager
def volume(fs):
    root=Path(tempfile.mkdtemp(prefix='moon-media-')).resolve()
    mount=root/'mount'
    image=root/'trial.sparseimage'
    mount.mkdir()
    if shutil.disk_usage(root).free<2*1024**3:
        raise RuntimeError('Insufficient space to run the disk-image trial')
    try:
        # Keep Finder and unrelated volumes out of the test.
        subprocess.run(['hdiutil','create','-quiet','-size','160m','-fs',fs,'-volname','BMVERIFY',
                        '-type','SPARSE',image],check=True,timeout=60)
        subprocess.run(['hdiutil','attach','-nobrowse','-noautoopen','-quiet','-mountpoint',mount,image],
                       check=True,timeout=60)
        assert mount.is_mount() and mount.stat().st_dev!=root.stat().st_dev
        assert 80*MIB<shutil.disk_usage(mount).total<=180*MIB
        job=mount/'verification'
        job.mkdir()
        yield job
    finally:
        for i in range(3):
            if not mount.is_mount():
                break
            if subprocess.run(['hdiutil','detach','-quiet',mount],timeout=45).returncode:
                time.sleep(1)
        if mount.is_mount():
            raise RuntimeError(f'Could not unmount the test image at {mount}')
        mount.rmdir()
        image.unlink(missing_ok=True)
        root.rmdir()
        print(fs,'image detached and removed')


def stages(job):
    return [p for p in job.iterdir() if p.name.startswith('.blood-tmp-')]


def interrupt(tool,paths,job):
    original=job/'alignment.csv'
    original.write_bytes(b'preserve this CSV')
    gate=job/'go'
    p=subprocess.Popen([tool,'overlap','7',*paths],cwd=job,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        start=time.monotonic()
        while not (job/'ready-7').exists():
            assert p.poll() is None and time.monotonic()-start<15
            time.sleep(.002)
        gate.touch()
        while not stages(job):
            assert p.poll() is None and time.monotonic()-start<16
        p.send_signal(signal.SIGSTOP)
        _,status=os.waitpid(p.pid,os.WUNTRACED)
        assert os.WIFSTOPPED(status)
        assert original.read_bytes()==b'preserve this CSV'
        p.kill()
        assert p.wait(timeout=10)==-signal.SIGKILL
    finally:
        if p.poll() is None:
            p.kill()
            p.wait(timeout=10)
    pending=stages(job)
    assert len(pending)==1 and original.read_bytes()==b'preserve this CSV'
    previous=digest(pending[0])
    print('Interrupted bytes',pending[0].stat().st_size)
    # A later attempt must leave another writer's work alone.
    subprocess.run([tool,'overlap','8',*paths],cwd=job,check=True,timeout=45)
    assert original.read_bytes()==b'8'*(16*MIB)
    assert pending==stages(job) and previous==digest(pending[0])
    pending[0].unlink()
    original.unlink()
    print('Interrupted replacement preserved previous data and retry succeeded')


def low_space(cli,tool,paths,job):
    original=job/'alignment.csv'
    original.write_bytes(b'preserve this CSV')
    (job/'go').touch()
    image=job/'result.fit'
    fill=job/'ballast'
    block=os.urandom(MIB)
    space=shutil.disk_usage(job)
    assert space.total<=180*MIB and job.stat().st_dev!=job.parent.parent.stat().st_dev
    # Reported APFS free space includes a variable metadata reserve.
    # Measure capacity on this tiny image instead of trusting an estimate.
    def fill_to_limit(f):
        for _ in range(182):
            try:
                f.write(block)
            except OSError as e:
                if e.errno!=errno.ENOSPC:
                    raise
                return f.tell()
        raise AssertionError('Disk image did not reach its declared capacity')

    reserve=job/'reserve'
    with reserve.open('xb') as f:
        f.write(block*2)
        f.flush()
        os.fsync(f.fileno())
    with fill.open('xb',buffering=0) as f:
        assert fill_to_limit(f)>32*MIB
    reserve.unlink()
    probe=job/'capacity'
    with probe.open('xb',buffering=0) as f:
        capacity=fill_to_limit(f)
    probe.unlink()
    print('Reported free bytes',shutil.disk_usage(job).free,'measured writable',capacity)
    assert 0<capacity<min(paths[0].stat().st_size,4*MIB)
    cmd=[cli,'process',paths[0],image]
    before=digest(original)
    stack=[cli,'stack','mean',image,*paths]
    for operation in (cmd,stack,[tool,'overlap','4',*paths]):
        p=subprocess.run(operation,cwd=job,capture_output=True,timeout=60)
        assert p.returncode==1 and not image.exists() and digest(original)==before and not stages(job), (p.returncode,p.stderr[:100])
        print('Write refused',p.stderr.decode()[:110].strip())
    fill.unlink()
    subprocess.run(stack,cwd=job,check=True,timeout=60)
    assert not stages(job)
    print('Streamed stack retried',digest(image))
    image.unlink()
    subprocess.run(cmd,cwd=job,check=True,timeout=60)
    p=subprocess.run([cli,'info',image],cwd=job,capture_output=True,timeout=15)
    assert p.returncode==0
    check=digest(image)
    assert subprocess.run(cmd,cwd=job,capture_output=True,timeout=60).returncode==1
    assert digest(image)==check
    subprocess.run([tool,'overlap','5',*paths],cwd=job,check=True,timeout=45)
    assert original.read_bytes()==b'5'*(16*MIB) and not stages(job)
    print('Low-space recovery succeeded. FITS',check)
    return check



def collision(cli,source,job):
    # Independent reference bytes for each simultaneous writer.
    operations=['mirror','offset=3','offset=9','offset=27']
    with tempfile.TemporaryDirectory() as work:
        references=[]
        for i,op in enumerate(operations):
            out=Path(work)/f'{i}.fit'
            subprocess.run([cli,'process',source,out,op],check=True)
            references.append(digest(out))
        assert len(set(references))==len(operations)
    for k in range(3):
        path=job/f'race-{k}.fit'
        jobs=[]
        try:
            for op in operations:
                jobs.append(subprocess.Popen([cli,'process',source,path,op],cwd=job,stderr=subprocess.PIPE,stdout=subprocess.PIPE))
            replies=[p.communicate(timeout=45) for p in jobs]
            passed=[i for i,p in enumerate(jobs) if p.returncode==0]
            print('Concurrent trial',k,'winner',passed)
            assert len(passed)==1 and digest(path)==references[passed[0]]
            for i,p in enumerate(jobs):
                if i not in passed:
                    assert p.returncode==1 and b'Output exists' in replies[i][1]
            assert not stages(job)
        finally:
            for p in jobs:
                if p.poll() is None:
                    p.terminate()
                    p.wait(timeout=10)



def restart(cli,paths,job):
    cp=job/'night.bmresume'
    fresh=job/'fresh.fit'
    subprocess.run([cli,'stack','mean',fresh,*paths],cwd=job,check=True,timeout=60)
    expected=digest(fresh)
    out=job/'replay.fit'
    cmd=[cli,'resume','mean',cp,out,*paths]
    subprocess.run(cmd,cwd=job,check=True,timeout=60)
    assert digest(out)==expected
    out.unlink()
    files={p:digest(p) for p in job.glob('night.bmresume*')}
    first=job/'night.bmresume.tile.0'
    assert first in files
    marker=job/'night.bmresume.changed'
    marker.write_bytes(b'other writer')
    assert subprocess.run(cmd,cwd=job,capture_output=True,timeout=60).returncode==1
    assert not out.exists() and marker.read_bytes()==b'other writer'
    marker.unlink()
    original=first.read_bytes()
    first.write_bytes(b'wrong tile')
    assert subprocess.run(cmd,cwd=job,capture_output=True,timeout=60).returncode==1
    assert not out.exists() and first.read_bytes()==b'wrong tile'
    first.write_bytes(original)
    subprocess.run(cmd,cwd=job,check=True,timeout=60)
    assert digest(out)==expected and all(digest(k)==v for k,v in files.items())
    print('Restart',len(files)-1,'tiles, quarantined and incorrect records refused, recovered',expected)


def shared_checkpoint(cli,paths,job):
    # Different requests racing for a previously unused checkpoint name
    # must never replace a winner's manifest, output or tiles.
    modes=['mean','sum','min','max']
    cp=job/'shared.bmresume'
    outs=[job/f'{m}.fit' for m in modes]
    jobs=[]
    try:
        for m,out in zip(modes,outs):
            jobs.append(subprocess.Popen([cli,'resume',m,cp,out,*paths],
                                         cwd=job,stderr=subprocess.PIPE,stdout=subprocess.PIPE))
        for p in jobs:
            p.communicate(timeout=60)
        passed=[i for i,p in enumerate(jobs) if p.returncode==0]
        print('Shared checkpoint', [p.returncode for p in jobs])
        assert len(passed)==1 and all(p.returncode in (0,1) for p in jobs)
        i=passed[0]
        assert [p for p in outs if p.exists()]==[outs[i]] and not stages(job)
        files={p:digest(p) for p in job.glob('shared.bmresume*')}
        assert cp in files and len(files)>1
        check=job/'check.fit'
        replay=job/'checked.fit'
        subprocess.run([cli,'stack',modes[i],check,*paths],cwd=job,check=True,timeout=60)
        subprocess.run([cli,'resume',modes[i],cp,replay,*paths],cwd=job,check=True,timeout=60)
        assert digest(outs[i])==digest(check)==digest(replay)
        assert all(digest(k)==v for k,v in files.items())
    finally:
        for p in jobs:
            if p.poll() is None:
                p.kill()
                p.wait(timeout=10)


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('pairs',type=Path)
    arg.add_argument('--fs',choices=['APFS','ExFAT','HFS+'],nargs='+',default=['APFS','HFS+','ExFAT'])
    args=arg.parse_args()
    paths=[args.pairs.resolve()/'development'/k/'input.fit' for k in ('ibcj01ttq','ibcj04jdq')]
    before=list(map(digest,paths))
    checks=set()
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)/'build'
        build(root,reader.ROOT,False,'report.blood.in')
        for fs in args.fs:
            print('Testing',fs)
            with volume(fs) as job:
                interrupt(root/'sample',paths,job)
                checks.add(low_space(args.cli.resolve(),root/'sample',paths,job))
                cli=args.cli.resolve()
                collision(cli,paths[0],job)
                restart(cli,paths,job)
                shared_checkpoint(cli,paths,job)
                csv=subprocess.check_output([cli,'registration','field',*paths],timeout=45)
                for mode in ('session','csv'):
                    for case in ('prior','edit','locked','new','race','race-existing'):
                        conflict(root/'sample',cli,mode,paths,case,csv,job)
                assert before==list(map(digest,paths))
    assert len(checks)==1


if __name__=='__main__':
    main()
