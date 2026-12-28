"""Measure culling latency on the eight full field development lights in lco-night.json."""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def verify(data):
    rows = json.loads((ROOT/'tracking/lco-night.json').read_text())
    inputs = []
    for r in rows:
        if r['split'] != 'development':
            continue
        p = data/(str(int(r['id']))+'.fits.fz')
        with p.open('rb') as f:
            assert hashlib.file_digest(f,'sha256').hexdigest()==r['sha256']
        inputs.append(p)
    assert len(inputs)==8
    return inputs


def compile_trial(root, source, before):
    root.mkdir()
    for f in ('package.blood','package.lock'):
        shutil.copyfile(source/f,root/f)
    shutil.copytree(source/'src',root/'src')
    main=root/'src/main.blood'
    main.write_text(main.read_text().split('pub fn main()')[0])
    entry='reader_before.blood.in' if before else 'reader.blood.in'
    shutil.copyfile(ROOT/'tests'/entry,root/'src/test_input.blood')
    subprocess.run(['blood','pkg','fetch'],cwd=root,check=True)
    subprocess.run(['blood','build','-o','sample'],cwd=root,check=True)


def trial(root, paths, before, flag):
    with tempfile.TemporaryDirectory() as work:
        cmd=['/usr/bin/time','-l',root/'sample',*paths,'--headless-render','view.png','--frames','1000',flag]
        proc=subprocess.run(cmd,cwd=work,capture_output=True,timeout=140,text=True)
        if proc.returncode:
            print(proc.stdout, proc.stderr)
            raise RuntimeError('Interaction check failed')
    metrics=[]
    timing=defaultdict(list)
    for line in proc.stdout.splitlines():
        if line.startswith('Metrics,'):
            metrics.append(line)
        elif re.fullmatch('[A-Za-z]+,[0-9]+',line):
            label,value=line.split(',')
            timing[label].append(int(value)/1e6)
    assert len(metrics)==8
    print('Previous' if before else 'Current',flag)
    for key,values in timing.items():
        p95=sorted(values)[math.ceil(len(values)*0.95)-1]
        print(key,len(values),'p95',round(p95,3),'max',round(max(values),3),'ms')
        if not before and key in ('Browse','Cancel','Paint'):
            assert p95<=100 and max(values)<=500
    if not before:
        assert len(timing['Browse'])==4 and len(timing['Cancel'])==1 and len(timing['Selected'])==1
        assert timing['Paint']
        assert len(timing['Quiescent'])==1 and max(timing['Quiescent'])<=500
    else:
        assert len(timing['Preview'])==len(timing['Thumb'])==5
    rss=re.search(r'(\d+)\s+maximum resident set size',proc.stderr)
    assert rss
    print('Peak bytes',rss[1],'quality digest',hashlib.sha256('\n'.join(metrics).encode()).hexdigest(),flush=True)
    return metrics


def main():
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw',type=Path)
    parser.add_argument('--baseline',type=Path,required=True)
    parser.add_argument('--trials',type=int,default=1)
    args=parser.parse_args()
    if args.trials<1:
        parser.error('trials must be positive')
    raw=args.raw.resolve()
    paths=verify(raw)
    with tempfile.TemporaryDirectory() as scratch:
        old,new=Path(scratch)/'old',Path(scratch)/'new'
        compile_trial(old,args.baseline.resolve(),True)
        compile_trial(new,ROOT,False)
        reference=trial(old,paths,True,'--compact')
        for _ in range(args.trials):
            for flag in ('--compact','--default'):
                assert trial(new,paths,False,flag)==reference
    assert paths==verify(raw)


if __name__=='__main__':
    main()
