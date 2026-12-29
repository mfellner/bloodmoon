"""Audit extraction beside a live edit in two offscreen Mac window sizes."""
import argparse
from collections import defaultdict
import math
from pathlib import Path
import shutil
import subprocess
import tempfile

from astropy.io import fits
import numpy as np

from planes import create
from sutherland_ui import build, sha256

ROOT=Path(__file__).resolve().parents[1]


def run(binary,source,expected,target,width):
    target.mkdir()
    for name in ['original.fz','changed.fz']:
        shutil.copyfile(source,target/name)
    flag='--compact' if width==760 else '--default'
    with (target/'trial.log').open('x') as out:
        subprocess.run([binary,ROOT/'assets/orion.jpg',flag,'--headless-render','view.png','--frames','4096'],
                       cwd=target,timeout=65,stdout=out,check=True)
    assert sha256(target/'original.fz')==sha256(source)
    assert not list(target.glob('.blood-tmp-*')) and not (target/'changed.fz').exists()
    lines=(target/'trial.log').read_text().splitlines()
    for key,(digest,check) in expected.items():
        assert sha256(target/(key+'.fit'))==digest
        msg=next(v for v in lines if v.startswith('Saved '+key+' only'))
        assert {'PASS':'verified','FAILED':'failed','MISSING':'missing'}[check] in msg
    timing=defaultdict(list)
    for line in lines:
        label,_,ns=line.rpartition(',')
        if ns.isdigit():timing[label].append(int(ns)/1e6)
    for key in ['Start','Paint','Pause','Cancel','Quiescent','Total']:
        times=timing[key]
        assert len(times)>=5 if key=='Paint' else len(times)==1
        p95=sorted(times)[math.ceil(len(times)*.95)-1]
        print(width,key,len(times),'p95',round(p95,2),'max',round(max(times),2),'ms')
        if key!='Total':
            assert max(times)<=500
            if key not in ('Cancel','Quiescent'):assert p95<=100
    print(width,'Matched CLI on SCI, BPM and ERR, cancel after staging, retry, source loss, reopen, undo and redo')


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('target',type=Path)
    arg.add_argument('--source',type=Path)
    a=arg.parse_args()
    a.target.mkdir()
    source=a.source or a.target/'generated.fits.fz'
    if not a.source:create(source)
    before=sha256(source)
    expected={}
    with tempfile.TemporaryDirectory() as work:
        app=Path(work)/'app'
        with fits.open(source) as obs:
            for key in ('SCI','BPM','ERR'):
                output=Path(work)/(key+'.fit')
                subprocess.run([a.cli,'plane',source,key,output],check=True,timeout=60)
                data,h=fits.getdata(output,header=True)
                np.testing.assert_array_equal(obs[key].data,data)
                expected[key]=sha256(output),h['BMCKSUM']
                output.unlink()
        build(app,template='planes_ui.blood.in')
        for width in [760,1170]:run(app/'trial',source,expected,a.target/str(width),width)
    assert sha256(source)==before


if __name__=='__main__':main()
