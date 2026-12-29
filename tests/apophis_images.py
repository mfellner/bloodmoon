"""Audit all three Apophis image planes and retain the CLI science outputs.

Embedded checksum mismatches exit nonzero after all numerical comparisons.
Run tests/apophis.py first. Point this test at the matching receipts.json.
"""
import argparse
from datetime import datetime
import json
from pathlib import Path
import subprocess
import tempfile

from astropy.io import fits
import numpy as np

from apophis import TRACK,acquire,inventory
from standard_images import images
from standards import sha,write


def run(cli,source,row,folder,receipt,issues):
    assert acquire(source.parent,row,False)==receipt
    def invoke(*args,code=0):
        proc=subprocess.run([cli,*args],cwd=folder,timeout=90,capture_output=True)
        assert proc.returncode==code,(row['id'],proc.stderr[:140])
        return proc.stdout
    invoke('process',source,'all.fit',code=1)
    assert not (folder/'all.fit').exists()
    record=dict(id=row['id'],planes={})
    with fits.open(source) as f,tempfile.TemporaryDirectory(dir=folder) as temp:
        h=f['SCI'].header
        for key in ['FILTER','OBJECT','TELID','SITEID','INSTRUME','OBSTYPE']:
            assert h[key]==row[key],key
        for key in ['RLEVEL','EXPTIME','REQNUM']:assert float(h[key])==row[key],key
        assert h['TIMESYS']=='UTC' and datetime.fromisoformat(h['DATE-OBS']+'+00:00')==datetime.fromisoformat(row['DATE_OBS'])
        record['wcs_error']=h.get('WCSERR')
        for key,_,status in images(source,receipt,issues):
            data=f[key].data
            version=f[key].header.get('EXTVER',1)
            assert type(version) is int and version==1
            assert data.shape==(2042,3054) and np.isfinite(data).all()
            assert data.dtype.kind==('u' if key=='BPM' else 'f')
            dest=folder/(str(row['id'])+'.fit') if key=='SCI' else Path(temp)/(key+'.fit')
            cmd=['plane',source,key,dest]
            msg=invoke(*cmd)
            assert status.encode() in msg and (b'warning' in msg.lower())==(status!='PASS')
            with fits.open(dest) as out:
                out.verify('exception')
                assert len(out)==1
                oh=out[0].header
                assert oh['BITPIX']==-32 and oh['BMPLANE']==key and oh['BMCKSUM']==status
                assert all(k not in oh for k in ('CHECKSUM','DATASUM','EXTVER','EXTNAME'))
                np.testing.assert_array_equal(out[0].data,data)
                if key=='SCI':
                    for k in ['TIMESYS','EXPTIME','DATE-OBS','FILTER','OBJECT','WCSERR','SATURATE','MAXLIN',
                              'CTYPE1','CTYPE2','CRPIX1','CRPIX2','CRVAL1','CRVAL2','CD1_1','CD1_2','CD2_1','CD2_2']:
                        assert oh.get(k)==h.get(k),k
            receipt_hash=sha(dest)
            invoke(*cmd,code=1)
            assert sha(dest)==receipt_hash
            record['planes'][key]=dict(check=status,sha256=receipt_hash,samples=int(data.size))
    assert sha(source)==receipt['sha256']
    print(row['id'],'exact SCI BPM ERR',sum(p['samples'] for p in record['planes'].values()),flush=True)
    return record


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for name in ['cli','raw','receipts','out']:arg.add_argument(name,type=Path)
    arg.add_argument('--split',choices=['development','validation'],default='development')
    arg.add_argument('--first',action='store_true')
    a=arg.parse_args()
    if a.first and a.split!='development':arg.error('No validation subsampling')
    cli=a.cli.resolve(strict=True)
    receipts=json.loads(a.receipts.read_bytes())
    locked=TRACK/f'apophis-{a.split}.json'
    if locked.exists():
        truth=json.loads(locked.read_bytes())
        assert receipts==(truth[:1] if a.first else truth)
    a.out.mkdir()
    issues=[]
    audit=dict(cli=sha(cli),receipts=sha(a.receipts),images=[],failures=issues)
    rows=[row for seq in inventory(a.split).values() for row in seq]
    for row,r in zip(rows[:1] if a.first else rows,receipts,strict=True):
        source=a.raw.resolve()/row['filename']
        audit['images'].append(run(cli,source,row,a.out.resolve(),r,issues))
    assert sha(cli)==audit['cli']
    write(a.out,'audit',audit)
    print('Compared',len(audit['images']),'observations,',len(issues),'failed embedded checks')
    assert not issues,('FITS checksum failures',issues)


if __name__=='__main__':main()
