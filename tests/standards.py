"""Acquire public Johnson B,V exposures and select standards without reading pixels.

The output directory must be new. For selection alone use --reference-only.
Only request temporarily signed URLs from the official archive. Never log them.
"""
import argparse
from datetime import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import tempfile
from urllib.parse import urlencode
from urllib.request import urlopen

from omega import sha

TRACK=Path(__file__).resolve().parents[1]/'tracking'
PLAN=TRACK/'standards-plan.json'
LOCK='86149d581c21ff674007fe27302ab625a72f3c3af871e51980bc1c1522d95023'
COLUMNS='Id,GaiaEDR3,Name,Collect,RAGdeg,DEGdeg,Bmag,e_Bmag,nB,Vmag,e_Vmag,nV,BinFlag,VarFlag,HighQual'
PUBLIC='https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?'
QUERY={'-source':'J/A+A/664/A109/table5','-out.max':'unlimited','-out':COLUMNS,'-sort':'Id'}
TABLE='0a8ebc6e4e212d7d69ecb869f7bc02d130d33d6eabe3851ca5504ee7c9eb5e9f'
COUNTS={'RU149':54,'L92':11,'SA95':16,'SA104':9,'SA110':10,'L113':11}


def fetch(url,limit,timeout):
    try:
        assert url.startswith('https://')
        with urlopen(url,timeout=timeout) as f:
            assert f.geturl().startswith('https://') and f.status==200
            data=f.read(limit+1)
            assert 0<len(data)<=limit
            return data
    except Exception:
        raise RuntimeError('Public download failed. Check availability and size limits.') from None


def verified_file(path,download,limit,get,verify):
    assert not path.is_symlink()
    if not path.exists():
        if not download:raise FileNotFoundError(path.name)
        if shutil.disk_usage(path.parent).free<9*1024**3:
            raise OSError('Insufficient disk space')
        data=get()
        verify(data)
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            src=Path(tmp)/'download'
            src.write_bytes(data)
            src.chmod(0o400)
            os.link(src,path)
    assert path.is_file() and 0<path.stat().st_size<=limit
    data=path.read_bytes()
    verify(data)
    return data


def table_lines(data):
    lines=[line for line in data.decode().splitlines() if not line.startswith('#') and line.strip()]
    assert len(lines)==237459+3 and lines[0].split('\t')==COLUMNS.split(',')
    # VizieR can return a different physical order even with -sort=Id.
    lines[3:]=sorted(lines[3:],key=lambda line:int(line.split('\t',1)[0]))
    assert hashlib.sha256('\n'.join(lines).encode()).hexdigest()==TABLE
    return lines[3:]


def catalog(root,download,fields):
    size=44*1024**2
    data=verified_file(root/'catalog-full.tsv',download,size,
                       lambda:fetch(PUBLIC+urlencode(QUERY),size,180),table_lines)
    rows=table_lines(data)
    nearby={key:[] for key in fields}
    last=0
    for line in rows:
        number,gaia,name,origin,a,d,b,eb,nb,v,ev,nv,binary,var,hq=line.split('\t')
        number=int(number)
        assert number>last
        last=number
        if not a.strip() or not d.strip():continue
        d=float(d)
        if abs(d)>2:continue
        a=float(a)
        for key,info in fields.items():
            x,y=info['center']
            if abs(a-x)>=.25 or abs(d-y)>=.25:continue
            def value(t):
                return float(t) if t.strip() else math.nan
            near=dict(id=number,ra=a,dec=d,B=value(b),V=value(v),e_B=value(eb),e_V=value(ev))
            good=(abs(a-x)<.19 and abs(d-y)<.19 and gaia.strip() and
                  value(binary)==0 and value(var)==0 and value(hq)==1 and
                  value(nb)>=3 and value(nv)>=3 and
                  0<=near['e_B']<=.02 and 0<=near['e_V']<=.02 and
                  13<=near['B']<=18 and 13.3<=near['V']<=17.5)
            nearby[key].append((near,bool(good)))
    selected={}
    seen=set()
    for key,here in nearby.items():
        # This rectangular RA, Dec cut is confined to the equatorial fields.
        # Exclude another tabulated source within 15 arcsec in that plane
        # unless at least 4 mag fainter in each reported band.
        stars=[]
        for r,good in here:
            if not good:continue
            if any(q!=r and (q['ra']-r['ra'])**2+(q['dec']-r['dec'])**2<(15/3600)**2
                   and (q['V']<r['V']+4 or q['B']<r['B']+4) for q,_ in here):continue
            assert r['id'] not in seen
            seen.add(r['id'])
            r['check']=len(stars)%3==1
            stars.append(r)
        assert len(stars)==COUNTS[key] and sum(r['check'] for r in stars)>=3
        selected[key]=stars
        print(key,len(stars),'stars,',sum(r['check'] for r in stars),'blind checks')
    return selected


def frames(root,key,info,download):
    b,v=info['frames']
    assert [b['FILTER'],v['FILTER']]==['B','V'] and b['REQNUM']==v['REQNUM']
    assert b['filename'].split('-')[:2]==v['filename'].split('-')[:2]
    dates=[datetime.fromisoformat(r['DATE_OBS'].replace('Z','+00:00')) for r in (b,v)]
    assert abs((dates[0]-dates[1]).total_seconds())<=480
    size=160*1024**2
    for row in (b,v):
        source=root/row['filename']
        def get():
            reply=fetch(f"https://archive-api.lco.global/frames/{row['id']}/",1024**2,60)
            item=json.loads(reply)
            assert all(item[k]==v for k,v in row.items() if k!='md5')
            assert item['OBSTYPE']=='STANDARD' and item['RLEVEL']==91 and item['OBJECT']==key
            assert item['version_set'][0]['md5']==row['md5']
            return fetch(item['url'],size,240)
        def verify(data):
            assert data.startswith(b'SIMPLE  =') and len(data)%2880==0
            assert hashlib.md5(data,usedforsecurity=False).hexdigest()==row['md5']
        data=verified_file(source,download,size,get,verify)
        result=dict(id=row['id'],size=len(data),sha256=hashlib.sha256(data).hexdigest())
        assert result['sha256']==sha(source)
        print(key,row['FILTER'],row['id'],len(data),result['sha256'],flush=True)
        yield result


def selection(split):
    assert sha(PLAN)==LOCK
    plan=json.loads(PLAN.read_bytes())
    return {k:v for k,v in plan.items() if v['split']==split}


def checked_receipts(raw,split,path=None):
    """Also allow the first frozen run to use its fresh acquisition receipts."""
    stored=TRACK/f'standards-{split}.json'
    if path is None:path=stored
    rows=json.loads(path.read_bytes())
    if stored.is_file():assert rows==json.loads(stored.read_bytes())
    frames=[row for info in selection(split).values() for row in info['frames']]
    assert len({r['id'] for r in rows})==len(rows)==len(frames)
    for row,receipt in zip(frames,rows,strict=True):
        source=raw/row['filename']
        assert not source.is_symlink() and source.is_file()
        assert 0<source.stat().st_size==receipt['size']<=256*1024**2
        assert row['id']==receipt['id'] and sha(source)==receipt['sha256']
        with source.open('rb') as f:
            assert hashlib.file_digest(f,'md5').hexdigest()==row['md5']
    return {r['id']:r for r in rows}


def write(output,name,data):
    with (output/(name+'.json')).open('x') as out:
        json.dump(data,out,indent=2,allow_nan=False)
        out.write('\n')


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('raw',type=Path)
    arg.add_argument('output',type=Path)
    arg.add_argument('--split',choices=['development','validation'],default='development')
    arg.add_argument('--fetch',action='store_true')
    arg.add_argument('--reference-only',action='store_true')
    a=arg.parse_args()
    if a.fetch:a.raw.mkdir(parents=True,exist_ok=True)
    a.output.mkdir()
    fields=selection(a.split)
    write(a.output,'stars',catalog(a.raw,a.fetch,fields))
    expected={'development':'530630c5451bc3a2aa387e8714fdbc92cf33fbaa8b809504262f4a85f2738659',
              'validation':'e61ac116221354a7ee4337f3d38247b0ec4b899a9b1bafbfb70f42b0fbfe8a3d'}
    assert sha(a.output/'stars.json')==expected[a.split]
    print('Star list SHA-256',expected[a.split],flush=True)
    if a.reference_only:return
    rows=[row for key,info in fields.items() for row in frames(a.raw,key,info,a.fetch)]
    write(a.output,'receipts',rows)
    receipt=TRACK/f'standards-{a.split}.json'
    if receipt.is_file():assert rows==json.loads(receipt.read_bytes())


if __name__=='__main__':main()
