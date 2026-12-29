"""A user-selected input can be a link. No output may traverse a link."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from session import frame


def exercise(cli,root,native=False):
    def run(*args,ok=True):
        p=subprocess.run([cli,*args],cwd=root,capture_output=True,timeout=12)
        assert p.returncode==(0 if ok else 1),(args[0],p.returncode,p.stderr[:100])
        return p.stdout

    originals=root/'originals'
    originals.mkdir()
    folder=root/'list'
    folder.mkdir()
    stamp=1700000000123
    saved={}
    for name,value in [('a',-2),('b',4),('changed',7)]:
        path=originals/(name+'.fit')
        saved[path]=frame(value)
        path.write_bytes(saved[path])
        os.utime(path,ns=(stamp*1000000,)*2)
        path.chmod(0o400)

    a,b=originals/'a.fit',originals/'b.fit'
    ref=folder/'first.fit'
    light=folder/'other light.fit'
    ref.symlink_to('../originals/a.fit')
    light.symlink_to(b)
    chain=folder/'chain.fit'
    chain.symlink_to(ref.name)
    missing=folder/'missing.fit'
    missing.symlink_to('absent.fit')
    cycle=folder/'cycle.fit'
    cycle.symlink_to('cycle.fit')
    for command in ('info','header'):
        expected=run(command,a)
        assert run(command,ref)==expected and run(command,chain)==expected
    # A linked directory or named pipe is not a regular image. Reject it
    # before opening an input stream that could block indefinitely.
    pipe=root/'empty.pipe'
    os.mkfifo(pipe)
    for name,value in [('folder',originals),('stream',pipe)]:
        path=folder/(name+'.fit')
        path.symlink_to(value)
        run('info',path,ok=False)
        dest=root/(name+'-bad.fit')
        run('stack','mean',dest,ref,path,ok=False)
        assert not dest.exists()
    plain=root/'control.fit'
    run('stack','mean',plain,a,b)
    expected=plain.read_bytes()
    linked=root/'linked.fit'
    run('stack','mean',linked,chain,light)
    assert linked.read_bytes()==expected
    for cmd in ('info','header'):
        for broken in (missing,cycle):
            run(cmd,broken,ok=False)
    failed=root/'failed.fit'
    for broken in (missing,cycle):
        run('stack','mean',failed,ref,broken,ok=False)
        assert not failed.exists()
    print('Relative, absolute and chained inputs passed. Missing and cyclic inputs refused.')

    # Full content digests from the independent session.py fixtures.
    digest=['9d30b089c3c852de742eb5d006b9567a7c8981400b4f98f58fe1c4ccf006e08c',
            'fb3b46c037f1f4bfc08dfc6add1558ceb709ad9602a8f31f1ae33217ff936f07']
    keys=[f'{len(saved[a])}:{stamp}:0:{p.name}' for p in (ref,light)]
    rows=[['Blood Moon 3','off','mean','0','0'],keys,['on','on'],
          ['fit','4','.3','.4','auto','-8','800','3'],digest]
    session=root/'selection.bmoon'
    session.write_text(json.dumps(rows))
    run('session','verify',session,light,ref)
    out=root/'session.fit'
    run('session','stack',session,out,light,ref)
    assert out.read_bytes()==expected
    cp=root/'night.bmresume'
    for name in ('initial','resumed'):
        target=root/(name+'.fit')
        run('resume','mean',cp,target,ref,light)
        assert target.read_bytes()==expected
    manifest=cp.read_bytes()
    tiles={p:p.read_bytes() for p in root.glob('*.tile.*')}
    assert tiles
    # The two FITS targets have equal lengths, dates and common prefixes.
    light.unlink()
    light.symlink_to(originals/'changed.fit')
    run('session','verify',session,light,ref,ok=False)
    run('resume','mean',cp,failed,ref,light,ok=False)
    assert not failed.exists() and cp.read_bytes()==manifest
    assert {p:p.read_bytes() for p in root.glob('*.tile.*')}==tiles
    light.unlink()
    light.symlink_to(b)
    run('session','verify',session,light,ref)
    retry=root/'retried.fit'
    run('resume','mean',cp,retry,ref,light)
    assert retry.read_bytes()==expected
    print('Session, resume, same-size same-date replacement refusal and retry passed.')

    # User-picked outputs and checkpoint manifests remain directory entries.
    dest=root/'dest.fit'
    dest.symlink_to(a)
    for target in (dest,missing):
        run('stack','mean',target,ref,light,ok=False)
        assert target.is_symlink()
    assert not (folder/'absent.fit').exists()
    alias=root/'alias.bmresume'
    alias.symlink_to(cp)
    run('resume','mean',alias,failed,ref,light,ok=False)
    assert alias.is_symlink() and not failed.exists() and cp.read_bytes()==manifest
    assert all(p.read_bytes()==data and (p.stat().st_mode&0o777)==0o400 for p,data in saved.items())
    print('No output traversal, no overwritten originals and no linked checkpoint accepted.')
    if native:
        from sutherland_ui import build
        app=root/'app'
        build(app,template='linked_ui.blood.in')
        for link,path in [('replacement',originals/'changed.fit'),('restore',a),('again',originals/'changed.fit')]:
            (folder/(link+'.fit')).symlink_to(path)
        subprocess.run([app/'trial','--linked-fixtures'],cwd=folder,check=True,timeout=30)
        assert all(p.read_bytes()==data for p,data in saved.items())


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as work:
        exercise(Path(sys.argv[1]).resolve(strict=True),Path(work),sys.argv[2:]==["--native"])
