"""Recreate signed science-plane means independently from the motion CSV.

Requires the same files as apophis_motion.py. No network. A failed
registration is recorded and never replaced with an easier alignment.
"""
import argparse
import csv
import json
from pathlib import Path
import subprocess

from astropy.io import fits
import numpy as np
from scipy.ndimage import shift

from apophis import inventory,TRACK
from apophis_motion import subsets,HEADER
from standards import sha,write


def reference(inputs,shifts):
    total=None
    for p,(dx,dy) in zip(inputs,shifts,strict=True):
        z=fits.getdata(p).astype('f4')
        assert z.ndim==2 and np.isfinite(z).all()
        plane=shift(z,(-dy,-dx),order=1,mode='constant',cval=np.nan,prefilter=False) if dx or dy else z
        if total is None:
            total=np.zeros(z.shape)
            count=np.zeros(z.shape,dtype='i4')
        valid=np.isfinite(plane)
        total[valid]+=plane[valid]
        count+=valid
    assert total is not None and count.min()>0
    return (total/count).astype('f4'),count


def ulps(x,y):
    # Map negative and positive IEEE 754 values to monotonically ordered
    # integers with a common rank for both signs of zero.
    def code(z):
        i=z.astype('f4',copy=False).view('i4').astype('i8')
        return np.where(i<0,-2147483648-i,i)
    return np.abs(code(x)-code(y))


def load_inputs(planes,motion,cli,split):
    fields=inventory(split)
    record=json.loads((motion/'motion.json').read_bytes())
    assert record['cli']==sha(cli)
    audit=json.loads((planes/'audit.json').read_bytes())
    locked=TRACK/f'apophis-{split}-audit.json'
    if locked.exists():assert audit['images']==json.loads(locked.read_bytes())['images']
    ids={row['id']:row['planes']['SCI']['sha256'] for row in audit['images']}
    assert set(ids)=={r['id'] for rows in fields.values() for r in rows}
    keys=set()
    for k,rows in fields.items():
        for case,idx in subsets(len(rows)).items():
            key=k+'-'+case
            keys.add(key)
            assert record['trials'][key]['ids']==[rows[i]['id'] for i in idx]
    assert set(record['trials'])==keys
    return record,ids


def applied(motion,name,trial):
    csv_file=motion/f'{name}-utc_refined.csv'
    assert sha(csv_file)==trial['methods']['utc_refined']['csv']
    header,*body=csv_file.read_text().splitlines()
    assert header==HEADER and len(body)==len(trial['ids'])
    rows=list(csv.DictReader([header,*body]))
    for i,r in enumerate(rows):
        assert r['light']==str(i+1) and r['unit']=='utc_minute'
        assert r['status']==('refined' if i else 'reference')
    values=np.array([[float(r[k]) for k in ('dx_px','dy_px')] for r in rows])
    assert np.isfinite(values).all() and (values[0]==0).all()
    return values


def compare(inputs,offsets,out):
    expected,count=reference(inputs,offsets)
    actual,h=fits.getdata(out,header=True)
    assert h['BITPIX']==-32 and actual.shape==expected.shape and np.isfinite(actual).all()
    assert 'CTYPE1' not in h and 'CTYPE2' not in h
    q=ulps(expected,actual)
    return dict(sha256=sha(out),pixels=q.size,exact=int((q==0).sum()),over_one=int((q>1).sum()),
                max_ulp=int(q.max()),max_error=float(np.abs(expected-actual).max()),
                coverage=[int(count.min()),int(count.max())],negative=int((actual<0).sum()))


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for k in ['cli','planes','motion','out']:arg.add_argument(k,type=Path)
    arg.add_argument('--split',choices=['development','validation'],default='development')
    a=arg.parse_args()
    a.out.mkdir()
    record,ids=load_inputs(a.planes,a.motion,a.cli,a.split)
    def verified():
        assert record['cli']==sha(a.cli)
        for i,digest in ids.items():assert sha(a.planes/f'{i}.fit')==digest
    verified()
    result=dict(cli=record['cli'],trials={},failed=[])
    for name,trial in record['trials'].items():
        paths=[(a.planes/f'{i}.fit').resolve() for i in trial['ids']]
        out=(a.out/(name+'.fit')).resolve()
        method=trial['methods'].get('utc_refined')
        if not method:
            result['trials'][name]=dict(reference_failure=True)
            result['failed'].append(name)
            continue
        p=subprocess.run([a.cli.resolve(),'stack','mean',out,method['option'],*paths],
                         cwd=a.out,capture_output=True,timeout=240)
        assert p.returncode==method['status']
        if p.returncode:
            assert not out.exists() and ('Light '+str(method['failed_light'])+' ').encode() in p.stderr
            row=dict(failed_light=method['failed_light'])
        else:
            row=compare(paths,applied(a.motion,name,trial),out)
            assert row['coverage'][1]==len(paths)
        print(name,row,flush=True)
        result['trials'][name]=row
        if name in record['failed'] or p.returncode or row['over_one']:result['failed'].append(name)
    verified()
    write(a.out,'means',result)
    assert not result['failed'],result['failed']


if __name__=='__main__':main()
