"""Exercise native FITS output, peak memory, cancellation and publication."""
import argparse
import json
import os
from pathlib import Path
import re
import resource
import signal
import statistics
import subprocess
import tempfile
import time

from astropy.io import fits
import numpy as np

from large_calibration import controls, digest

MIB = 1024*1024


def measured(cli, args, folder):
    cmd = ['/usr/bin/time','-l',cli,*args]
    p = subprocess.run(cmd,cwd=folder,timeout=180,capture_output=True)
    assert p.returncode == 0, p.stderr[:200]
    return int(re.search(rb'(\d+)\s+maximum resident set size',p.stderr)[1])


def short(folder):
    rng = np.random.default_rng(413087)
    group = []
    for i in range(5):
        a = rng.integers(-3500,3501,(3,303,437)).astype('f4')/16
        a[:,:,0] = 0
        a[0,80,54] = -991+i
        a[2,-1,-1] = 19000+i
        hdr = fits.Header({'OBJECT':'linear','FILTER':'RGB'})
        path = folder/f'color-{i}.fits'
        fits.writeto(path,a,header=hdr)
        path.chmod(0o400)
        group.append(path)
    return group


def test_outputs(cli, raw, folder):
    big = controls(raw)
    color = short(folder)
    original = list(map(digest,color))
    summary = {}
    out = folder/'master.fit'

    def trial(name, args, source=None):
        assert not out.exists()
        rss = measured(cli,args,folder)
        size = out.stat().st_size
        assert size%2880 == 0 and not list(folder.glob('.blood-tmp-*'))
        if source:
            x,y = [fits.getdata(p) for p in source]
            result = fits.getdata(out,memmap=True)
            assert result.shape == x.shape == y.shape and result.dtype.str == '>f4'
            for start in range(0,x.size,1<<20):
                s = slice(start,start+(1<<20))
                ref = ((x.ravel()[s].astype('f8')+y.ravel()[s])/2).astype('f4')
                np.testing.assert_array_equal(result.ravel()[s],ref)
        sha = digest(out)
        summary[name] = dict(sha=sha, bytes=size, rss=rss)
        print(name,size,rss,sha,flush=True)
        out.unlink()
        return sha

    trial('full',['stack','mean',out,*big],big)
    plain = trial('rgb',['stack','mean',out,*color[:2]],color[:2])
    for mode in ('mean','median','weighted','sigma','trim','sum','min','max','rejection'):
        expected = trial(mode,['stack',mode,out,*color])
        for i in range(2):
            actual = trial(f'{mode}-{i}',['resume',mode,mode+'.bmresume',out,*color])
            assert actual == expected
        if mode=='mean':
            assert expected != plain
    for mode in ('mean','weighted'):
        expected = trial('bias-'+mode,['calibrate','LLBBB',mode,out,*color])
        for i in range(2):
            args = ['calibrate','LLBBB',mode,out,'--checkpoint=bias-'+mode+'.bmresume',*color]
            assert trial(f'bias-{mode}-{i}',args) == expected
    assert list(map(digest,color)) == original and controls(raw)==big
    return summary


def exercise_failures(cli, raw, expected, folder):
    # Only disposable exports are eligible for replacement. No --force call
    # targets a real exposure or an alias of one.
    inputs = controls(raw)
    target = folder/'result.fit'
    cmd = [cli,'stack','mean',target,*inputs]
    before = b'previous result'
    other = b'another writer!'
    assert len(before)==len(other)
    stale = folder/'.blood-tmp-older-session'
    stale.write_bytes(b'other stage')

    def stages():
        assert stale.read_bytes()==b'other stage'
        return [p for p in folder.glob('.blood-tmp-*') if p!=stale]

    def full_volume():
        # Return a short write followed by EFBIG from this child alone.
        signal.signal(signal.SIGXFSZ,signal.SIG_IGN)
        limit = MIB+173
        resource.setrlimit(resource.RLIMIT_FSIZE,(limit,limit))

    for replace in (False,True):
        if replace:
            target.write_bytes(before)
        result = subprocess.run(cmd+(['--force'] if replace else []),cwd=folder,
                                preexec_fn=full_volume,timeout=90,capture_output=True)
        assert result.returncode==1 and not stages(), result.stderr[:130]
        assert (target.read_bytes()==before if replace else not target.exists())
        target.unlink(missing_ok=True)
        print('Write interrupted at size limit, prior export',replace,flush=True)

    for fault in ('new','edit','substitute','stage','kill','corrupt'):
        replace = fault in ('edit','substitute')
        if replace:
            target.write_bytes(before)
        with subprocess.Popen(cmd+(['--force'] if replace else []),cwd=folder,
                              stdout=subprocess.DEVNULL,stderr=subprocess.PIPE) as child:
            try:
                stop = time.monotonic()+60
                while not stages() or stages()[0].stat().st_size<2880+4*131072:
                    assert child.poll() is None and time.monotonic()<stop
                    time.sleep(.001)
                child.send_signal(signal.SIGSTOP)
                _,status = os.waitpid(child.pid,os.WUNTRACED)
                assert os.WIFSTOPPED(status)
                partial, = stages()
                assert partial.stat().st_size < expected['bytes']
                assert (target.read_bytes()==before if replace else not target.exists())
                if fault=='kill':
                    child.kill()
                    assert child.wait(timeout=10)==-signal.SIGKILL and not target.exists()
                    assert stages()==[partial]
                    partial.unlink()
                    print('Killed before publication',flush=True)
                    continue
                if fault=='corrupt':
                    assert partial.stat().st_size>=2880
                    with partial.open('r+b') as change:
                        change.seek(128)
                        change.write(b'X')
                elif fault=='stage':
                    partial.unlink()
                    partial.write_bytes(other)
                elif fault=='edit':
                    stamp = target.stat()
                    target.write_bytes(other)
                    os.utime(target,ns=(stamp.st_atime_ns,stamp.st_mtime_ns))
                else:
                    if replace:
                        target.unlink()
                    target.write_bytes(other)
                child.send_signal(signal.SIGCONT)
                _,err = child.communicate(timeout=90)
                assert child.returncode==1, err[:150]
                if fault=='corrupt':
                    assert not target.exists()
                elif fault=='stage':
                    assert not target.exists() and partial.read_bytes()==other
                    partial.unlink()
                else:
                    assert target.read_bytes()==other
                    target.unlink()
                assert not stages()
                print('Refused',fault,flush=True)
            finally:
                if child.poll() is None:
                    child.kill()
    # Discover an invalid value only after publishing earlier tiles privately.
    bad = np.zeros((1024,1024),dtype='f4')
    good = folder/'good.fit'
    late = folder/'late.fit'
    fits.writeto(good,bad)
    bad[-1,-1] = np.nan
    fits.writeto(late,bad)
    run = subprocess.run([cli,'stack','mean',target,good,late],
                         cwd=folder,timeout=30,capture_output=True)
    assert run.returncode==1 and not target.exists() and not stages()
    target.write_bytes(before)
    subprocess.run([*cmd,'--force'],cwd=folder,check=True,timeout=90)
    assert digest(target)==expected['sha'] and not stages()
    assert controls(raw)==inputs
    print('Nonfinite tail refused, guarded retry exact',flush=True)


def compare(before, after, raw, expected, folder):
    files = controls(raw)
    target = folder/'master.fit'
    records = {'before':[], 'after':[]}
    for i in range(6):
        order = [('before',before),('after',after)]
        for label, binary in order[::1 if i%2==0 else -1]:
            start = time.monotonic()
            rss = measured(binary,['stack','mean',target,*files],folder)
            elapsed = time.monotonic()-start
            assert digest(target)==expected['sha'] and target.stat().st_size==expected['bytes']
            target.unlink()
            if i:
                records[label].append((elapsed,rss))
    for label, series in records.items():
        wall,rss = zip(*series)
        print(label,'wall s median min max',*[round(f(wall),4) for f in (statistics.median,min,max)],
              'RSS bytes median min max',*[f(rss) for f in (statistics.median,min,max)],flush=True)
    assert max(r for _,r in records['after']) < min(64*MIB,min(r for _,r in records['before']))
    assert files == controls(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cli',type=Path)
    parser.add_argument('raw',type=Path)
    parser.add_argument('summary',type=Path)
    parser.add_argument('--baseline',type=Path)
    parser.add_argument('--compare',type=Path,help='Time five alternating pairs with a prior CLI')
    parser.add_argument('--faults',action='store_true',help='Inject late failures into a private destination')
    opts = parser.parse_args()
    cli = opts.cli.resolve()
    raw = opts.raw.resolve()
    with tempfile.TemporaryDirectory() as work:
        result = test_outputs(cli,raw,Path(work))
    with opts.summary.open('x') as output:
        json.dump(result,output,indent=2)
    if opts.baseline:
        before = json.loads(opts.baseline.read_text())
        assert before.keys()==result.keys()
        for key in before:
            assert before[key]['sha']==result[key]['sha'], key
        assert result['full']['rss'] < before['full']['rss']
    assert result['full']['rss'] < 64*MIB, result['full']
    if opts.compare:
        with tempfile.TemporaryDirectory() as work:
            compare(opts.compare.resolve(),cli,raw,result['full'],Path(work))
    if opts.faults:
        with tempfile.TemporaryDirectory() as work:
            exercise_failures(cli,raw,result['full'],Path(work))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
