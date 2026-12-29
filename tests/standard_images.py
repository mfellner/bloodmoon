"""Audit original BANZAI products and round trips of their individual image HDUs.

Run after standards.py. --slices tests only individual compressed HDUs with a
minimal primary header. No sliced output counts as opening an original.
"""
import argparse
import io
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from astropy.io import fits

from standards import selection,sha,TRACK


def images(raw,entry,issues):
    b=raw.read_bytes()
    assert len(b)==entry['size'] and sha(raw)==entry['sha256']
    with fits.open(io.BytesIO(b),disable_image_compression=True) as f:
        assert [x.name for x in f]==['PRIMARY','SCI','CAT','BPM','ERR']
        assert f[0].header['NAXIS']==0
        pos=0
        for k in f:
            part=k.fileinfo()
            assert part['hdrLoc']==pos
            pos=part['datLoc']+part['datSpan']
            for name,check in [('CHECKSUM',k.verify_checksum),('DATASUM',k.verify_datasum)]:
                if name in k.header and check()!=1:
                    issues.append((entry['id'],k.name,name))
                    print(entry['id'],k.name,name,'failed. Continuing diagnostics on pinned archive bytes.',flush=True)
        assert pos==len(b)
        empty=io.BytesIO()
        fits.PrimaryHDU().writeto(empty)
        for key in ('SCI','BPM','ERR'):
            h=f[key]
            loc=h.fileinfo()
            assert h.header['ZCMPTYPE']=='RICE_1'
            start=loc['hdrLoc']
            stop=loc['datLoc']+loc['datSpan']
            status='FAILED' if any(r[:2]==(entry['id'],key) for r in issues) else (
                'PASS' if all(k in h.header for k in ('CHECKSUM','DATASUM')) else 'MISSING')
            yield key,empty.getvalue()+b[start:stop],status
    assert sha(raw)==entry['sha256']


def compare(cli,root,raw,row,record,slices,issues):
    cmd=[cli,'process',raw,root/'discard.fit']
    test=subprocess.run(cmd,cwd=root,capture_output=True,timeout=60)
    # A generic conversion must never silently discard auxiliary HDUs.
    assert test.returncode==1 and not (root/'discard.fit').exists()
    with fits.open(raw) as f:
        h=f['SCI'].header
        assert h['FILTER']==row['FILTER'] and h['EXPTIME']==row['EXPTIME']
        assert h['WCSERR']==0 and (h['CTYPE1'],h['CTYPE2'])==('RA---TAN','DEC--TAN')
        for key,b,status in images(raw,record,issues):
            data=f[key].data
            assert data.shape==(4096,4096) and np.isfinite(data).all()
            if key=='BPM':assert data.dtype==np.uint8
            elif key=='ERR':assert (data>=0).all()
            else:assert data.min()<0 and data.max()>1
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                source=Path(tmp)/'slice.fits.fz'
                dest=Path(tmp)/'single.fit'
                if slices:
                    source.write_bytes(b)
                    np.testing.assert_array_equal(fits.getdata(source),data)
                    args=['process',source,dest]
                else:args=['plane',raw,key,dest]
                test=subprocess.run([cli,*args],cwd=root,capture_output=True,timeout=60)
                assert test.returncode==0,(raw.name,key,test.stderr[:150])
                with fits.open(dest) as out:
                    out.verify('exception')
                    assert len(out)==1
                    np.testing.assert_array_equal(data,out[0].data)
                    oh=out[0].header
                    assert oh['BITPIX']==-32 and oh['NAXIS']==2
                    if not slices:
                        assert oh['BMPLANE']==key and oh['BMCKSUM']==status
                        assert status.encode() in test.stdout
                        if status=='FAILED':assert b'warning' in test.stdout.lower()
                    assert 'CHECKSUM' not in oh and 'DATASUM' not in oh
                    if key=='SCI':
                        for k in ('EXPTIME','OBJECT','FILTER','SATURATE','DATE-OBS','CTYPE1','CTYPE2',
                                  'CD1_1','CD1_2','CD2_1','CD2_2','CRPIX1','CRPIX2','CRVAL1','CRVAL2'):
                            assert oh[k]==h[k],k
                print(row['id'],key,'exact',data.size,'samples',float(data.min()),float(data.max()),sha(dest),flush=True)
                if not slices:
                    before=sha(dest)
                    r=subprocess.run([cli,*args],cwd=root,capture_output=True,timeout=60)
                    assert r.returncode==1 and sha(dest)==before
    assert sha(raw)==record['sha256']


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('raw',type=Path)
    arg.add_argument('--split',choices=['development','validation'],default='development')
    arg.add_argument('--slices',action='store_true')
    a=arg.parse_args()
    cli=a.cli.resolve()
    rows=json.loads((TRACK/f'standards-{a.split}.json').read_bytes())
    receipts={r['id']:r for r in rows}
    issues=[]
    with tempfile.TemporaryDirectory() as work:
        for field in selection(a.split).values():
            for row in field['frames']:
                raw=a.raw.resolve()/row['filename']
                compare(cli,Path(work),raw,row,receipts.pop(row['id']),a.slices,issues)
    assert not receipts
    assert not issues,('FITS checksum failures',issues)


if __name__=='__main__':main()
