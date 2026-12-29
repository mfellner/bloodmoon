"""Verify the offscreen Mac report and stack against the CLI on public SCI.

The file panel replies are simulated. The scene, worker, cancellation, disk
writes and reopen use the Mac code. Run after apophis_means.py.
"""
import argparse
from collections import defaultdict
import json
from math import ceil
import os
from pathlib import Path
import re
import subprocess
import tempfile

import reader
from apophis_means import load_inputs
from stack_latency import build
from standards import sha,write


def run(tool,paths,method,size,expected,tmp):
    values=method['option'].split('=')[1].split(',')
    assert len(values)==4
    args=[size,str(len(paths)),','.join(values[:2]),','.join(values[2:]),*paths]
    p=subprocess.run(['/usr/bin/time','-l',tool,*args,'--headless-render','view.png','--frames','1000'],
                     cwd=tmp,env={**os.environ,'HOME':str(tmp)},capture_output=True,timeout=140,text=True)
    if p.returncode:
        print(p.stdout[-300:],p.stderr[:220],flush=True)
        raise RuntimeError('Mac scene refused')
    assert sha(tmp/'motion.csv')==method['csv']
    assert sha(tmp/'master.fits')==expected
    timings=defaultdict(list)
    for k,i in re.findall(r'(?m)^([a-zA-Z]+),([0-9]+)$',p.stdout):timings[k].append(int(i)/1.e6)
    summary={}
    for k,count in [('Submit',2),('Cancel',2),('Stopped',2),('Stack',1),('Report',1),('Export',1),('Paint',None)]:
        v=sorted(timings[k])
        if count is None:assert len(v)>=10
        else:assert len(v)==count
        summary[k]={'n':len(v),'p95':v[ceil(.95*len(v))-1],'max':v[-1]}
    peak=int(re.search(r'(\d+)\s+maximum resident set size',p.stderr)[1])
    ok=(summary['Paint']['p95']<=100 and max(timings['Submit']+timings['Export'])<=100 and
        max(timings['Cancel']+timings['Stopped'])<=500)
    print(size,'max cancel, stop, export, paint p95 ms, peak RSS',*(round(summary[k]['max'],3) for k in
          ('Cancel','Stopped','Export')),round(summary['Paint']['p95'],3),peak,flush=True)
    return dict(passed=ok,rss=peak,ms=summary)


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for k in ['cli','planes','motion','means','out']:arg.add_argument(k,type=Path)
    arg.add_argument('--split',choices=['development','validation'],default='development')
    a=arg.parse_args()
    a.out.mkdir()
    record,ids=load_inputs(a.planes,a.motion,a.cli,a.split)
    means=json.loads((a.means/'means.json').read_bytes())
    assert record['cli']==means['cli']
    def verified():
        for i,digest in ids.items():assert sha(a.planes/f'{i}.fit')==digest
        assert sha(a.cli)==record['cli']
    verified()
    result=dict(cli=record['cli'],trials={},failed=[])
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        build(root/'tool',reader.ROOT,False,'apophis_mac.blood.in')
        for name,trial in record['trials'].items():
            print(name,flush=True)
            data=result['trials'][name]={}
            if 'sha256' not in means['trials'][name]:
                result['failed'].append(name)
                continue
            method=trial['methods']['utc_refined']
            expected=means['trials'][name]['sha256']
            assert sha(a.means/(name+'.fit'))==expected
            assert sha(a.motion/(name+'-utc_refined.csv'))==method['csv']
            paths=[(a.planes/f'{i}.fit').resolve() for i in trial['ids']]
            data.update(fits=expected,csv=method['csv'])
            for size in ['compact','standard']:
                with tempfile.TemporaryDirectory(dir=root) as tmp:
                    data[size]=run(root/'tool/sample',paths,method,size,expected,Path(tmp))
            if name in means['failed'] or not all(data[k]['passed'] for k in ('compact','standard')):
                result['failed'].append(name)
    verified()
    write(a.out,'mac',result)
    assert not result['failed'],result['failed']


if __name__=='__main__':main()
