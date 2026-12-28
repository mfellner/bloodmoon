"""Reopen a full Holomon session, restart a cancelled reduction and compare the master."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

import blake3
import numpy as np
from astropy.io import fits


ROOT=Path(__file__).resolve().parents[1]


def verify(raw):
    rows=json.loads((ROOT/'tracking/holomon.json').read_text())
    paths=[]
    for name,digest,*_ in rows:
        path=raw/name
        with path.open('rb') as f:
            assert hashlib.file_digest(f,'sha256').hexdigest()==digest
        paths.append(path)
    assert len(paths)==420
    return paths


def trial(tool, paths, reference, flag, cli):
    with tempfile.TemporaryDirectory() as work:
        cmd=['/usr/bin/time','-l',tool,*paths,'--headless-render','view.png','--frames','5000',flag]
        p=subprocess.run(cmd,cwd=work,capture_output=True,timeout=420,text=True,env={**os.environ,'HOME':work})
        if p.returncode:
            print(p.stdout[-300:],p.stderr[:320])
            raise RuntimeError('Night trial failed')
        print(flag)
        metrics={}
        for line in p.stdout.splitlines():
            if re.fullmatch('[A-Za-z]+,[0-9]+',line):
                k,v=line.split(',')
                metrics.setdefault(k,[]).append(int(v) if k=='Restored' else int(v)/1e6)
        count, = metrics.pop('Restored')
        print('Restored samples',count)
        assert 0<count<2174144
        for k,values in metrics.items():
            p95=sorted(values)[math.ceil(len(values)*.95)-1]
            print(k,len(values),'p95',round(p95,3),'max',round(max(values),3),'ms')
        assert len(metrics['Key'])==419 and len(metrics['Photo'])==420
        assert len(metrics['Cancel'])==len(metrics['Total'])==1
        assert len(metrics['Pause'])==2 and len(metrics['Quiescent'])==1
        assert max(metrics['Cancel']+metrics['Pause']+metrics['Quiescent'])<=500
        assert len(metrics['Duration'])==3
        for k in ('Key','Stack','Verify','Duration'):
            assert sorted(metrics[k])[math.ceil(len(metrics[k])*.95)-1]<=100
        peak=re.search(r'(\d+)\s+maximum resident set size',p.stderr)
        assert peak
        session=json.loads((Path(work)/'observing.bmoon').read_text())
        assert session[0][0]=='Blood Moon 3' and len(session[4])==len(paths)
        for exposure,digest in zip(paths,session[4]):
            assert blake3.blake3(exposure.read_bytes()).hexdigest()==digest
        restored=Path(work)/'reopened.fits'
        a=fits.getdata(restored)
        b=fits.getdata(reference)
        print('Peak bytes',peak[1],'pixels',a.size,'differences',np.count_nonzero(a!=b),
              'max abs',float(np.max(np.abs(a-b))),'session bytes',(Path(work)/'observing.bmoon').stat().st_size)
        assert a.size==2174144 and np.array_equal(a,b)
        replay = [cli, 'session']
        args = ['observing.bmoon', *reversed(paths)]
        result = subprocess.run([*replay, 'verify', *args], cwd=work, capture_output=True, timeout=90)
        assert result.returncode == 0 and b'420 exposures' in result.stdout and b'353 lights' in result.stdout
        for output, options in [('existing.fit', ['--checkpoint=night.bmresume']), ('clean.fit', [])]:
            start = time.monotonic()
            cmd = [*replay, 'stack', 'observing.bmoon', output, *options, *reversed(paths)]
            job = subprocess.run(['/usr/bin/time', '-l', *cmd], cwd=work, capture_output=True, timeout=240, text=True)
            assert job.returncode == 0, job.stderr[:256]
            peak = re.search(r'(\d+)\s+maximum resident set size', job.stderr)
            assert peak
            assert (Path(work)/output).read_bytes() == restored.read_bytes()
            print('CLI', output, round(time.monotonic()-start,3), 's, peak bytes', peak[1], 'exact FITS')


def main(raw,reference,cli):
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    paths=verify(raw)
    with tempfile.TemporaryDirectory() as scratch:
        root=Path(scratch)
        for name in ('package.blood','package.lock'):
            shutil.copyfile(ROOT/name,root/name)
        shutil.copytree(ROOT/'src',root/'src')
        main=root/'src/main.blood'
        main.write_text(main.read_text().split('pub fn main()')[0])
        shutil.copyfile(ROOT/'tests/observing.blood.in',root/'src/test_observing.blood')
        subprocess.run(['blood','pkg','fetch'],cwd=root,check=True)
        subprocess.run(['blood','build','-o','sample'],cwd=root,check=True)
        for flag in ('--compact','--default'):
            trial(root/'sample',paths,reference,flag,cli)
    assert verify(raw)==paths


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
