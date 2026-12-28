"""Filter a verified observing list by light duration and replay on original frames."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time

import blake3
import numpy as np
from astropy.io import fits

import observing


def list_text(files, flags, selected, reference):
    keys, digests = [], []
    for path in files:
        stat = path.stat()
        keys.append(f'{stat.st_size}:{stat.st_mtime_ns//1000000}:0:{path.name}')
        digest = blake3.blake3()
        with path.open('rb') as f:
            while chunk := f.read(1024*1024):
                digest.update(chunk)
        digests.append(digest.hexdigest())
    return [['Blood Moon 3','off','mean',str(selected),str(reference)],keys,flags,
            ['pixel','2.5','0.234567890123','0.75','auto','-23','20000','3.456789012345'],digests]


def run(cli, root, args, expected=0):
    start = time.monotonic()
    p = subprocess.run([cli,'session',*args],capture_output=True,timeout=120,cwd=root)
    assert p.returncode==expected,(args[0],p.stderr[:220])
    return time.monotonic()-start


def fixtures(cli, root):
    files = []
    for i, t in enumerate([20,60.0001,60,60,60,None,0,1]):
        p = root/f'trial-{i}.fit'
        hdu = fits.PrimaryHDU(np.arange(32*32,dtype=np.float32).reshape(32,32))
        if t is not None:
            hdu.header['EXPTIME'] = t
        hdu.writeto(p)
        files.append(p)
    flags = ['on','on:R','on','on','off','off','onB','offD']
    original = list_text(files, flags, 1, 0)
    source = root/'before.bmoon'
    source.write_text(json.dumps(original))
    before = source.read_bytes()
    target = root/'after.bmoon'
    args = ['duration',source,target,'60',*reversed(files)]
    run(cli,root,args)
    data = json.loads(target.read_text())
    assert data[0]==['Blood Moon 3','off','mean','1','2']
    assert data[2]==['off','off:R','on','on','off','off','onB','offD']
    assert data[1]==original[1] and data[3:]==original[3:]
    run(cli,root,['verify',target,*files])
    written = target.read_bytes()
    run(cli,root,args,1)
    assert target.read_bytes()==written
    for bad in ['0','-1','1.0x','NaN','inf','1e300','0.001']:
        run(cli,root,['duration',source,'unexpected.bmoon',bad,*files],1)
    run(cli,root,['duration',source,source,'60',*files],1)
    run(cli,root,['duration',source,'unexpected.fit','60',*files],1)
    unpinned = root/'no-pin.bmoon'
    unpinned_data = json.loads(before)
    unpinned_data[0][4] = str(len(files))
    unpinned.write_text(json.dumps(unpinned_data))
    run(cli,root,['duration',unpinned,'still-unpinned.bmoon','60.0',*files])
    assert json.loads((root/'still-unpinned.bmoon').read_text())[0][4]==str(len(files))
    assert before==source.read_bytes()
    changed = json.loads(before)
    changed[2][5]='on'
    source.write_text(json.dumps(changed))
    run(cli,root,['duration',source,'unexpected.bmoon','60',*files],1)
    source.write_bytes(before)
    saved=files[5].read_bytes()
    try:
        files[5].write_bytes(saved[:-1]+b'x')
        run(cli,root,['duration',source,'unexpected.bmoon','60',*files],1)
    finally:
        files[5].write_bytes(saved)
    assert not list(root.glob('unexpected.*')) and before==source.read_bytes()
    print('Duration, alternate reference, exclusions, bands, view precision, conflicts and refusal passed')


def night(cli, root, raw, expected):
    files=observing.verify(raw)
    rows=json.loads((observing.ROOT/'tracking/holomon.json').read_text())
    assert len(files)==420
    flags=['on' if r[2].startswith('L') else 'on'+r[2][0] for r in rows]
    original=list_text(files,flags,53,52)
    source=root/'whole.bmoon'
    source.write_text(json.dumps(original))
    before=source.read_bytes()
    out=root/'sixty.bmoon'
    t=run(cli,root,['duration',source,out,'60',*reversed(files)])
    saved=json.loads(out.read_text())
    wanted=['off' if row[2].startswith('L') and row[5]!=60 else flag for row,flag in zip(rows,flags)]
    assert saved[2]==wanted and wanted.count('off')==52 and wanted.count('on')==353
    assert saved[:2]==original[:2] and saved[3:]==original[3:]
    assert source.read_bytes()==before
    t2=run(cli,root,['stack',out,'result.fit',*reversed(files)])
    data=(root/'result.fit').read_bytes()
    assert data==expected.read_bytes()
    print('420 original rows, 353 sixty-second lights, 15 calibrations, seconds',
          round(t,3),round(t2,3),'exact FITS',hashlib.sha256(data).hexdigest())


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('--holomon',nargs=2,type=Path,metavar=('RAW','FRESH_FITS'))
    a=arg.parse_args()
    with tempfile.TemporaryDirectory() as work:
        fixtures(a.cli.resolve(),Path(work))
        if a.holomon:
            night(a.cli.resolve(),Path(work),*a.holomon)
