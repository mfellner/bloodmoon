"""Audit TESS FFI receipts from the predeclared detector list.

Run with a dedicated cache and an empty new output path. Raw files remain
unchanged. No metadata or archive identifiers reach the solving CLI.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import urllib.request

from astropy.io import fits
import numpy as np

from omega import sha

TRACK=Path(__file__).resolve().parents[1]/'tracking'
PLAN=TRACK/'tess-plan.json'
LOCK='c6a89c600dac06e8b5bce2c55f95efff659c382741ab11ca4183a6042357cc17'
SOURCE='https://mast.stsci.edu/api/v0.1/Download/file/?uri=mast:TESS/product/'
LIMIT=40*1024**2


def checksum(data):
    # FITS one's-complement accumulation covers the complete HDU,
    # including blank card space and any filled data records.
    assert 0<len(data)<=LIMIT and len(data)%2880==0
    s=int(np.frombuffer(data,dtype='>u4').sum(dtype='u8'))
    while s>>32:s=(s&0xffffffff)+(s>>32)
    return s


def verify(data,key):
    assert data.startswith(b'SIMPLE  =') and len(data)<=LIMIT
    with fits.open(io.BytesIO(data),memmap=False) as f:
        f.verify('exception')
        assert len(f)==3 and f[0].shape==()
        dest=0
        for ext,hdu in enumerate(f):
            loc=hdu.fileinfo()
            assert dest==loc['hdrLoc'] and 'CHECKSUM' in hdu.header
            end=loc['datLoc']+loc['datSpan']
            assert end<=len(data) and checksum(data[dest:end])==0xffffffff
            dest=end
            if 'DATASUM' in hdu.header:
                assert hdu.verify_datasum()==1
            if ext:
                h=hdu.header
                assert hdu.shape==(2078,2136) and h['BITPIX']==-32
                assert f"{h['CAMERA']}-{h['CCD']}"==key
        assert dest==len(data)
        h=f[1].header
        assert h['BUNIT']=='electrons/s' and f[1].name.endswith(' cal')
        assert (h['CTYPE1'],h['CTYPE2'])==('RA---TAN-SIP','DEC--TAN-SIP')
        return int(h['DQUALITY'])


def obtain(path,key,fetch,mirror=False):
    assert not path.is_symlink()
    if not path.exists():
        if not fetch:raise FileNotFoundError(path.name)
        if shutil.disk_usage(path.parent).free<9*1024**3:
            raise RuntimeError('Insufficient free space')
        name=path.name
        sector=name.split('-')[1]
        url=f'https://stpubdata.s3.amazonaws.com/tess/public/ffi/{sector}/{name[4:8]}/{name[8:11]}/{key}/{name}' if mirror else SOURCE+name
        with urllib.request.urlopen(url,timeout=240) as f:
            assert f.geturl().startswith('https:') and f.status==200
            data=f.read(LIMIT+1)
        verify(data,key)
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            src=Path(tmp)/'download'
            src.write_bytes(data)
            src.chmod(0o400)
            os.link(src,path)
    assert path.is_file() and 0<path.stat().st_size<=LIMIT
    data=path.read_bytes()
    quality=verify(data,key)
    return dict(name=path.name,size=len(data),sha256=hashlib.sha256(data).hexdigest(),
                quality=quality)


def options(arg):
    split=arg.add_mutually_exclusive_group()
    split.add_argument('--reserved',action='store_true')
    split.add_argument('--spaced',action='store_true')


def inventory(raw,reserved,fetch,spaced=False,mirror=False,unavailable=None):
    """Continue after five flagged cadences only when recording the missing fields.

    Acquisition, solve and separation must still fail after writing their reports.
    An unreadable or corrupt input is never skipped.
    """
    assert not (reserved and spaced)
    source=TRACK/'tess-spaced-plan.json' if spaced else PLAN
    assert sha(source)==('b4f9088dcb417c39e55e5b462772c9926c8f57dbe0276f860b44308a67b57d38' if spaced else LOCK)
    plan=json.loads(source.read_bytes())
    label='spaced' if spaced else 'reserved' if reserved else 'development'
    receipt=TRACK/f'tess-{label}.json'
    expected=json.loads(receipt.read_bytes()) if receipt.is_file() else None
    if label=='development':assert expected is not None
    pos=0
    sectors=('3','5','7','9','11') if spaced else ('15','19','23') if reserved else ('1',)
    for sector in sectors:
        for key,(count,names) in plan[sector]['groups'].items():
            assert len(names)==5 and count>=50
            for name in names:
                assert re.fullmatch(rf'tess[0-9]{{13}}-s{int(sector):04}-{key}-[0-9]+-s_ffic\.fits',name)
                item=obtain(raw/name,key,fetch,mirror)
                record=dict(sector=int(sector),detector=key,**item)
                if expected is not None:
                    assert record==expected[pos],('Archive changed',name)
                pos+=1
                yield record
                if item['quality']==0:break
            else:
                if unavailable is None:
                    raise RuntimeError(f'No eligible cadence in sector {sector} detector {key}')
                unavailable.append([sector,key])
    if expected is not None:assert pos==len(expected)


def science(header):
    # TESS Science Data Products Description, Table 4. One-based, inclusive.
    for i,channel in enumerate('ABCD'):
        assert header['SCCS'+channel]==45+512*i and header['SCCE'+channel]==556+512*i
    assert (header['SCIROWS'],header['SCIROWE'])==(1,2048)
    return np.s_[0:2048,44:2092]


def extract(raw,rows,output):
    receipts=[]
    for row in rows:
        if row['quality']:continue
        src=raw/row['name']
        assert sha(src)==row['sha256']
        with fits.open(src) as f:
            h=f[1].header
            image=f[1].data[science(h)].astype(np.float32)
            assert image.shape==(2048,2048)
        bad=~np.isfinite(image)
        assert np.any(~bad)
        name='field%02d'%(len(receipts)+1)
        if bad.any():
            np.save(output/(name+'.mask.npy'),bad,allow_pickle=False)
            image[bad]=np.median(image[~bad])
        target=output/(name+'.fit')
        fits.PrimaryHDU(image).writeto(target)
        pixels,head=fits.getdata(target,header=True)
        assert set(head).issubset({'SIMPLE','BITPIX','NAXIS','NAXIS1','NAXIS2','EXTEND'})
        np.testing.assert_array_equal(pixels,image)
        entry=dict(file=target.name,masked=int(bad.sum()),sha256=sha(target))
        print(entry['file'],'masked',entry['masked'],entry['sha256'],flush=True)
        receipts.append(entry)
        assert sha(src)==row['sha256']
    with (output/'stripped.json').open('x') as out:
        json.dump(receipts,out,indent=2)
        out.write('\n')


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('raw',type=Path)
    arg.add_argument('output',type=Path)
    arg.add_argument('--fetch',action='store_true')
    arg.add_argument('--mirror',action='store_true',help='Use the STScI public AWS mirror for downloads')
    options(arg)
    a=arg.parse_args()
    if a.fetch:a.raw.mkdir(parents=True,exist_ok=True)
    a.output.mkdir()
    rows=[]
    unavailable=[]
    for row in inventory(a.raw,a.reserved,a.fetch,a.spaced,a.mirror,unavailable):
        print(row['name'],row['quality'],row['sha256'],flush=True)
        rows.append(row)
    assert sum(r['quality']==0 for r in rows)+len(unavailable)==(20 if a.spaced else 24 if a.reserved else 16)
    for name,data in [('receipts',rows),('unavailable',unavailable)]:
        with (a.output/(name+'.json')).open('x') as out:
            json.dump(data,out,indent=2)
            out.write('\n')
    extract(a.raw,rows,a.output)
    assert not unavailable,('No eligible cadence',unavailable)


if __name__=='__main__':main()
