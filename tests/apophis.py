"""Fetch only the locked public LCO exposures for one Apophis trial."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from standards import fetch,verified_file,write,sha,TRACK

PLAN=TRACK/'apophis-plan.json'
LOCK='b0138bed068ae6824a6210814af4e187661b74884d397b7f9a4b165d2f50fc41'


def inventory(split):
    assert sha(PLAN)==LOCK
    plan=json.loads(PLAN.read_bytes())
    all_rows=[r for group in plan.values() for r in group['frames']]
    assert len({r['id'] for r in all_rows})==len({r['filename'] for r in all_rows})==len(all_rows)==73
    result={}
    for camera,g in plan.items():
        if split!=g['split']:continue
        common={k:v for k,v in g.items() if k not in ('split','frames')}
        assert g['INSTRUME']==camera and g['OBJECT']=='Apophis' and g['FILTER']=='w'
        assert g['RLEVEL']==91 and g['OBSTYPE']=='EXPOSE'
        rows=[{**common,**row} for row in g['frames']]
        assert len(rows)==(28 if split=='development' else 15)
        assert all(r['DATE_OBS'].startswith('2021-03-15') and 19<r['EXPTIME']<21 for r in rows)
        assert all(l['DATE_OBS']<r['DATE_OBS'] for l,r in zip(rows,rows[1:]))
        result[camera]=rows
    assert len(result)==(1 if split=='development' else 3)
    return result


def acquire(folder,row,download):
    limit=128*1024**2
    path=folder/row['filename']
    assert re.fullmatch(r'[a-z0-9-]+[.]fits[.]fz',path.name) and path.parent==folder
    def get():
        entry=json.loads(fetch(f"https://archive-api.lco.global/frames/{row['id']}/",1024**2,90))
        assert all(entry[k]==v for k,v in row.items() if k!='md5')
        assert entry['version_set'][0]['md5']==row['md5']
        return fetch(entry['url'],limit,300)
    def verify(data):
        assert data.startswith(b'SIMPLE  =') and len(data)%2880==0
        assert hashlib.md5(data,usedforsecurity=False).hexdigest()==row['md5']
    b=verified_file(path,download,limit,get,verify)
    record=dict(id=row['id'],size=len(b),sha256=hashlib.sha256(b).hexdigest())
    assert record['sha256']==sha(path)
    return record


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('raw',type=Path)
    arg.add_argument('out',type=Path)
    arg.add_argument('--split',choices=['development','validation'],default='development')
    arg.add_argument('--fetch',action='store_true')
    arg.add_argument('--first',action='store_true',help='First development frame only')
    a=arg.parse_args()
    if a.first and a.split!='development':arg.error('Validation uses all three cameras')
    a.raw.mkdir(exist_ok=True)
    a.out.mkdir()
    records=[]
    for camera,rows in inventory(a.split).items():
        for row in rows[:1] if a.first else rows:
            print(camera,row['id'],flush=True)
            record=acquire(a.raw,row,a.fetch)
            print(record['size'],record['sha256'],flush=True)
            records.append(record)
    assert len(records)==(1 if a.first else (28 if a.split=='development' else 45))
    receipt=TRACK/f'apophis-{a.split}.json'
    if receipt.is_file():
        saved=json.loads(receipt.read_bytes())
        assert records==(saved[:1] if a.first else saved)
    write(a.out,'receipts',records)


if __name__=='__main__':main()
