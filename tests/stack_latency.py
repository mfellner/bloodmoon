"""Measure offscreen input through an actual registration step and cancel."""
import argparse
from collections import defaultdict
import hashlib
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import reader


def build(root,source,before,entry=None):
    root.mkdir()
    for f in ('package.blood','package.lock'):
        shutil.copyfile(source/f,root/f)
    shutil.copytree(source/'src',root/'src')
    main=root/'src/main.blood'
    main.write_text(main.read_text().split('pub fn main()')[0])
    entry=entry or ('stack_before.blood.in' if before else 'stack_latency.blood.in')
    shutil.copyfile(reader.ROOT/'tests'/entry,root/'src/latency.blood')
    subprocess.run(['blood','pkg','fetch'],cwd=root,check=True)
    subprocess.run(['blood','build','-o','sample'],cwd=root,check=True)


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def trial(root,paths,flag,baseline=False,expected=None,detector=False,dslr=False,calibrated=False):
    with tempfile.TemporaryDirectory() as work:
        cmd=['/usr/bin/time','-l',root/'sample',*paths,'--headless-render','view.png','--frames','1000',flag]
        if calibrated:
            assert len(paths)==24 and dslr
            cmd.append('--calibrated')
        if detector:
            cmd.append('--detector')
        if dslr:
            cmd.append('--dslr')
        p=subprocess.run(cmd,cwd=work,capture_output=True,timeout=140,text=True)
        if p.returncode:
            print(p.stdout[-520:],p.stderr[:220])
            raise RuntimeError('Registration probe failed')
        times=defaultdict(list)
        for line in p.stdout.splitlines():
            if re.fullmatch('[A-Za-z]+,[0-9]+',line):
                k,ns=line.split(',')
                times[k].append(float(ns)/1e6)
        print('Previous' if baseline else 'Current',flag)
        for k,values in times.items():
            p95=sorted(values)[math.ceil(.95*len(values))-1]
            print(k,len(values),'p95',round(p95,3),'max',round(max(values),3),'ms')
        print('Peak bytes',re.search(r'(\d+)\s+maximum resident set size',p.stderr)[1],flush=True)
        assert times['Cancel']
        if not baseline:
            assert len(times['Quiescent'])==len(times['Pause'])==len(times['Cancel'])==len(times['Total'])==1
            assert digest(Path(work)/'result.fit')==expected
            assert max(times['Cancel']+times['Pause'])<=500
            # Also bound when a retry can safely write the same checkpoint.
            assert max(times['Quiescent'])<=500
            assert len(times['Paint'])>=10
            assert sorted(times['Paint'])[math.ceil(.95*len(times['Paint']))-1]<=100
        return times


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('raw',type=Path)
    arg.add_argument('--cli',type=Path)
    arg.add_argument('--baseline',type=Path)
    arg.add_argument('--before-only',action='store_true')
    arg.add_argument('--detector',action='store_true',help='Use two full-size bias controls as weighted stress inputs')
    arg.add_argument('--trials',type=int,default=1)
    args=arg.parse_args()
    if args.trials<1:
        arg.error('Use at least one trial')
    def selected():
        if args.detector:
            from large_calibration import controls
            return controls(args.raw.resolve())
        return reader.verify(args.raw.resolve())[:2]
    paths=selected()
    if args.detector and (args.baseline or args.before_only):
        arg.error('Use the weighted driver for detector checks')
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        if args.baseline or args.before_only:
            build(root/'old',args.baseline.resolve() if args.baseline else reader.ROOT,True)
            trial(root/'old',paths,'--compact',True)
        if not args.before_only:
            build(root/'new',reader.ROOT,False)
            if args.cli is None:
                arg.error('--cli is required for comparison')
            reference=root/'reference.fit'
            command = ['weighted',reference] if args.detector else ['mean',reference,'--align']
            subprocess.run([args.cli.resolve(),'stack',*command,*paths],check=True)
            expected=digest(reference)
            print('CLI',expected)
            for i in range(args.trials):
                for flag in ['--compact','--default'][::1 if i%2==0 else -1]:
                    trial(root/'new',paths,flag,expected=expected,detector=args.detector)
    assert paths==selected()


if __name__=='__main__':
    main()
