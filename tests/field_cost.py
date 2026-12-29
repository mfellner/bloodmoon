"""Interleave Star patterns timings on two development fields and a dense control."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

from astropy.io import fits
import numpy as np

import field
import omega
import star_field
import tucanae


def dense(out):
    rng=np.random.default_rng(72)
    # Four unambiguous peaks per cell from a jittered square lattice.
    yy,xx=np.mgrid[:20,:20]
    xy=np.column_stack((xx.ravel(),yy.ravel()))*25.6+12.8+rng.uniform(-6,6,(400,2))
    peak=rng.uniform(80,140,len(xy))
    files=[]
    for j,offset in enumerate([(0,0),(.5,-.5)]):
        p=out/f'dense{j}.fit'
        fits.writeto(p,star_field.draw(xy+offset,peak,rng))
        p.chmod(0o400)
        files.append(p)
    return files


def measure(cli,kind,pair,target):
    stack=kind=='stack'
    args=['stack','mean',target,'--star-field'] if stack else ['registration',kind]
    now=time.perf_counter_ns()
    run=subprocess.run(['/usr/bin/time','-l',cli,*args,*pair],
                       capture_output=True,check=True,timeout=60)
    duration=(time.perf_counter_ns()-now)/1e6
    memory=int(re.search(rb'(\d+)\s+maximum resident set size',run.stderr)[1])
    if stack:
        checksum=omega.sha(target)
        size=target.stat().st_size
        target.unlink()
    else:
        assert b'unmatched' not in run.stdout
        checksum=hashlib.sha256(run.stdout).hexdigest()
        size=len(run.stdout)
    return dict(ms=duration,peak=memory,bytes=size,sha256=checksum)


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for key in ('before','after','omega','tucanae','out'):
        arg.add_argument(key,type=Path)
    arg.add_argument('--trials',type=int,default=10)
    arg.add_argument('--different-kernel',action='store_true',
                     help='Require changed stack files but identical geometry')
    a=arg.parse_args()
    assert a.trials>=5
    a.out.mkdir()
    cli=[p.resolve(strict=True) for p in (a.before,a.after)]
    groups={'dense':dense(a.out),
            'omega':[a.omega/i/'input.fit' for i in field.DEVELOPMENT[1]],
            'tuc':[a.tucanae/'2'/i/'input.fit' for i in tucanae.manifest('development')[1][1][:2]]}
    print('CLI',*[omega.sha(p) for p in cli],flush=True)
    for j,(label,files) in enumerate(groups.items()):
        before=[omega.sha(p) for p in files]
        for kind in ('star-field','star-pairs','stack'):
            target=a.out/'work.fit'
            rows=[[],[]]
            for i in range(-1,a.trials):
                for which in ((0,1) if (j+i)%2 else (1,0)):
                    test=measure(cli[which],kind,files,target)
                    if i>=0:
                        rows[which].append(test)
            report=dict(binaries=[omega.sha(p) for p in cli],inputs=before,rows=rows)
            (a.out/(label+'-'+kind+'.json')).write_text(json.dumps(report,indent=2))
            for samples in rows:
                assert len({q['sha256'] for q in samples})==1
            same=rows[0][0]['sha256']==rows[1][0]['sha256']
            assert same==(kind!='stack' or not a.different_kernel)
            elapsed=np.array([[r['ms'] for r in results] for results in rows])
            peak=np.array([[r['peak'] for r in results] for results in rows])
            print(label,kind,'median ms',np.round(np.median(elapsed,axis=1),3),
                  'median bytes',np.median(peak,axis=1).astype(int),'peak',peak.max(axis=1),
                  'wins',int((elapsed[0]>elapsed[1]).sum()),flush=True)
        assert before==[omega.sha(p) for p in files]


if __name__=='__main__':
    main()
