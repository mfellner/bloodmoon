"""Fetch only the locked visit and keep calibrated planes local."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from astropy.io import fits
import numpy as np

from dslr import sha
from flip_siril import write
from omega import ROOT
from tucanae import verify

PLAN = Path(__file__).resolve().parents[1]/'tracking/tarantula-inputs.json'
DIGEST = 'cc592ce6d1c4b870e38ad3d92d899ed1b6f03170ce0ae7eefec03796743149ea'


def selection(split):
    assert sha(PLAN)==DIGEST
    selected = [r for r in json.loads(PLAN.read_bytes())['products'] if r['split']==split]
    assert len(selected)==2
    return selected


def audit(path,row):
    assert path.is_file() and not path.is_symlink() and path.stat().st_size==row['bytes']
    checks = verify(path,row)
    with fits.open(path) as hd:
        z = hd['SCI'].data
        unit = hd['SCI'].header['BUNIT']
        assert hd['SCI'].header['BITPIX']==-32 and unit.upper()=='ELECTRONS/S'
        assert (hd['ERR'].data>=0).all() and hd['DQ'].data.dtype.kind in 'iu'
        return dict(id=row['id'],size=path.stat().st_size,sha256=sha(path),units=unit,
                    seconds=hd[0].header['EXPTIME'],extensions=len(hd),checks=checks,
                    negative=int(np.count_nonzero(z<0)),flagged=int(np.count_nonzero(hd['DQ'].data)))


def acquire(root,split,fetch):
    root.mkdir(exist_ok=True,parents=True)
    records = []
    for row in selection(split):
        path = root/(row['id']+'_flt.fits')
        if fetch and not path.exists():
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                part = Path(tmp)/path.name
                subprocess.run(['curl','-q','--fail','--silent','--show-error','--location',
                                '--proto','=https','--proto-redir','=https','--max-time','360',
                                '--max-filesize',str(row['bytes']),'--output',part,ROOT+path.name],
                               check=True,timeout=380)
                audit(part,row)
                part.chmod(0o400)
                path.hardlink_to(part)
        assert not path.stat().st_mode & 0o222
        records.append(audit(path,row))
        print(records[-1],flush=True)
    return records


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cache',type=Path)
    arg.add_argument('split',choices=['development','validation'])
    arg.add_argument('receipt',type=Path)
    arg.add_argument('--fetch',action='store_true')
    a=arg.parse_args()
    rows=acquire(a.cache,a.split,a.fetch)
    if a.receipt.exists():
        assert json.loads(a.receipt.read_bytes())==rows
    else:
        write(a.receipt,rows)
