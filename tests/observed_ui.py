"""Audit the observation report on the Mac host against original CLI output."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile

from sutherland_ui import build,sha256

ROOT=Path(__file__).resolve().parents[1]


def run(binary,target,width,image,table,expected,warning):
    target.mkdir()
    before=sha256(image),sha256(table)
    label=image.name
    with tempfile.TemporaryDirectory(dir=target) as temp:
        w=Path(temp)
        for src,filename in [(image,'original.fz'),(table,'stars.csv'),(table,'changed.csv')]:
            shutil.copyfile(src,w/filename)
        size='--compact' if width==760 else '--default'
        args=[binary,ROOT/'assets/orion.jpg',size,'--headless-render',target/'view.png','--frames','4096','--catalog']
        if not expected:args.append('--refuse')
        with (target/'trial.log').open('x') as out:
            subprocess.run(args,cwd=w,timeout=65,stdout=out,check=True)
        assert not list(w.glob('.blood-tmp-*'))
        assert before==(sha256(w/'original.fz'),sha256(w/'stars.csv'))==(sha256(image),sha256(table))
        lines=(target/'trial.log').read_text().splitlines()
        if not expected:
            assert not (w/'result.csv').exists()
            print(label,width,next(v for v in lines if v.startswith('Refused')))
            return
        assert not (w/'changed.csv').exists()
        assert sha256(w/'result.csv')==sha256(expected)
        assert ('check input checksums' in next(v for v in lines if v.startswith('CSV saved')))==warning
        shutil.copyfile(w/'result.csv',target/'result.csv')
    timing=defaultdict(list)
    for line in lines:
        key,_,ns=line.rpartition(',')
        if ns.isdigit():timing[key].append(int(ns)/1e6)
    for key in ['Start','Paint','Pause','Cancel','Quiescent','Total']:
        times=timing[key]
        assert len(times)>=5 if key=='Paint' else len(times)==1
        p95=sorted(times)[math.ceil(len(times)*.95)-1]
        print(label,width,key,len(times),'p95',round(p95,2),'max',round(max(times),2),'ms')
        if key!='Total':
            assert max(times)<=500
            if key not in ('Cancel','Quiescent'):assert p95<=100
    print(label,width,'Matched CLI after cancellation, changed list, retry, undo and redo')


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for name in ['generated','target']:arg.add_argument(name,type=Path)
    arg.add_argument('--originals',type=Path)
    arg.add_argument('--reports',type=Path)
    a=arg.parse_args()
    target=a.target.resolve()
    target.mkdir()
    cases=[('generated',a.generated/'valid.fits.fz',a.generated/'valid.csv',a.generated/'expected.csv',False),
           ('small',a.generated/'small.fits.fz',a.generated/'small.csv',a.generated/'small-expected.csv',False),
           ('masked',a.generated/'masked.fits.fz',a.generated/'masked.csv',None,False)]
    if a.originals:
        plan=json.loads((ROOT/'tracking/standards-plan.json').read_text())
        data=json.loads((a.reports/'results.json').read_text())
        assert data['observation'] and data['radius']==6
        for key,info in plan.items():
            if info['split']!=data['split']:continue
            for record in info['frames']:
                label=key+'-'+record['FILTER']
                result=data['fields'][key][record['FILTER']]['original']
                report=None if result['exit'] else a.reports/(label+'-original.csv')
                cases.append((label,a.originals/record['filename'],a.reports/(label+'.csv'),report,
                              any(x!='PASS' for x in result.get('checks',[]))))
        assert len(cases)==(7 if data['split']=='development' else 11)
    with tempfile.TemporaryDirectory() as work:
        app=Path(work)/'app'
        build(app,template='planes_ui.blood.in')
        for label,image,table,expected,warning in cases:
            for width in [760,1170]:
                run(app/'trial',target/(label+'-'+str(width)),width,image,table,expected,warning)


if __name__=='__main__':main()
