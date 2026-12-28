"""On macOS compare two Blood Moon registration builds without changing input files."""
import argparse
import hashlib
import re
import subprocess
import tempfile
import time
from pathlib import Path
from statistics import median

from registered_nights import sources


def measure(cli,files,roles,work):
    start=time.monotonic()
    p=subprocess.run(['/usr/bin/time','-l',cli,'registration','similarity','--roles='+roles,*files],
                     cwd=work,capture_output=True,check=True,timeout=300)
    dt=time.monotonic()-start
    peak=int(re.search(rb'(\d+)\s+maximum resident set size',p.stderr)[1])
    assert len(p.stdout.splitlines())==354 and p.stdout.count(b',unmatched,')==1
    assert p.stdout.splitlines()[178].startswith(b'178,unmatched,')
    return dt,peak,p.stdout


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('raw','old','new'):
        p.add_argument(name,type=lambda s:Path(s).resolve(strict=True))
    args=p.parse_args()
    groups=sources('holomon',args.raw)
    assert groups['L'][177].name=='hatp16b-275.fit'
    files=[f for group in groups.values() for f in group]
    roles=''.join(k*len(g) for k,g in groups.items())
    records={'old':[],'new':[]}
    with tempfile.TemporaryDirectory() as work:
        ref=measure(args.old,files,roles,work)[2]
        assert measure(args.new,files,roles,work)[2]==ref
        print('CSV SHA-256',hashlib.sha256(ref).hexdigest())
        for k in range(5):
            for name in (['old','new'] if k%2==0 else ['new','old']):
                dt,peak,csv=measure(getattr(args,name),files,roles,work)
                assert csv==ref
                print(k,name,round(dt,4),peak,flush=True)
                records[name].append((dt,peak))
        assert not list(Path(work).iterdir())
    sources('holomon',args.raw)
    for name,rows in records.items():
        for key,x in zip(('seconds','peak_bytes'),zip(*rows)):
            print(key,name,min(x),median(x),max(x))


if __name__=='__main__':
    main()
