"""Audit applied Blood Moon motion offsets, keeping every failure.

Run after apophis_images.py and apophis_positions.py with the same split.
No network. Only independently fitted endpoints enter CLI arguments.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess

import numpy as np

from apophis import TRACK,inventory
from apophis_positions import stats,summary
from standards import sha,write

HEADER='light,status,unit,step,predicted_x_px,predicted_y_px,measured_x_px,measured_y_px,dx_px,dy_px'


def subsets(n):
    k=n//3
    return {'full':list(range(n)),'gap':list(range(k))+list(range(n-k,n))}


def truth(frames):
    xy=np.array([[r['target']['x'],r['target']['y']] for r in frames])
    times=np.array([r['seconds'] for r in frames])
    elapsed=times/60
    assert times[0]==0 and np.all(np.diff(times)>0)
    return xy,elapsed


def rate(marks,span,utc):
    # Match the editor's two-point selection, including five decimal
    # places in the existing per-light mode.
    v=(marks[1]-marks[0])/span
    return [str(float(d)) if utc else format(d,'.5f') for d in v]


def assess(csv_bytes,pos,scale,unit,marks,velocity,refine):
    header,*body=csv_bytes.decode('ascii').splitlines()
    assert header==HEADER and len(body)==len(pos)
    rows=list(csv.DictReader([header,*body]))
    delta=pos-pos[0]
    prediction=scale[:,None]*np.array(velocity,dtype=float)
    measured=[]
    applied=[]
    for i,r in enumerate(rows):
        assert len(r)==10 and set(r)==set(HEADER.split(','))
        assert r['light']==str(i+1) and r['unit']==unit
        assert r['status']==('reference' if i==0 else 'refined' if refine else 'constant')
        assert abs(float(r['step'])-scale[i])<1e-8
        applied.append([float(r['dx_px']),float(r['dy_px'])])
        q=[r[k] for k in HEADER.split(',')[4:8]]
        if refine:
            np.testing.assert_allclose(np.array(q[:2],dtype=float),prediction[i]+marks[0],rtol=0,atol=1.e-6)
            measured.append([float(d) for d in q[2:]])
        else:assert q==['']*4
    applied=np.array(applied)
    assert np.isfinite(applied).all() and (applied[0]==0).all()
    if refine:
        measured=np.array(measured)
        assert np.isfinite(measured).all()
        np.testing.assert_allclose(measured-measured[0],applied,rtol=0,atol=2.e-8)
    else:np.testing.assert_allclose(applied,prediction,rtol=0,atol=1.e-6)
    held=slice(1,-1)
    err=applied-delta
    radii=np.linalg.norm(err,axis=1)
    scores=stats(radii[held])
    out=dict(csv=hashlib.sha256(csv_bytes).hexdigest(),
             displacement=scores,mean_error=list(err[held].mean(axis=0)),
             endpoint_error=float(radii[-1]),
             over_half=[i+1 for i,e in enumerate(radii) if e>.5])
    if refine:
        absolute=np.linalg.norm(measured-pos,axis=1)
        out['centroid']=stats(absolute[held])
        out['first_error']=float(absolute[0])
        out['last_error']=float(absolute[-1])
        out['identity_review']=[i+1 for i,e in enumerate(absolute) if e>1.5]
    out['passed']=bool(scores['rms']<=.5 and not out.get('identity_review'))
    return out


def series(cli,folder,name,frames,inputs):
    pos,elapsed=truth(frames)
    marks=np.rint(pos[[0,-1]]).astype(int)
    out=dict(marks=marks.tolist(),ids=[r['id'] for r in frames],seconds=frames[-1]['seconds'],methods={})
    # Formal radial errors assuming independent centroid noise by frame.
    sigma=np.array([r['target']['sigma'] for r in frames])
    out['reference_error']=stats(np.hypot(sigma[0],sigma[1:-1]))
    for utc,refine in [(False,False),(False,True),(True,False),(True,True)]:
        key=('utc' if utc else 'ordinal')+('_refined' if refine else '_constant')
        unit='utc_minute' if utc else 'light'
        scale=elapsed if utc else np.arange(len(pos))
        velocity=rate(marks,scale[-1],utc)
        spec=velocity+([str(x) for x in marks[0]] if refine else [])
        flag=('--track-utc=' if utc else '--track=')+','.join(spec)
        p=subprocess.run([cli,'registration',flag,*inputs],cwd=folder,timeout=120,capture_output=True)
        record=dict(option=flag,status=p.returncode)
        out['methods'][key]=record
        if p.returncode==1:
            assert not p.stdout
            match=re.search(rb'Light (\d+) ',p.stderr)
            assert match and b'target' in p.stderr.lower(),(name,key,p.stderr[:150])
            record.update(failed_light=int(match[1]),passed=False)
            print(name,key,'refused light',record['failed_light'],flush=True)
            continue
        assert p.returncode==0,(name,key,p.stderr[:150])
        (folder/f'{name}-{key}.csv').write_bytes(p.stdout)
        record.update(assess(p.stdout,pos,scale,unit,marks,velocity,refine))
        score=record['displacement']
        print(name,key,'RMS',round(score['rms'],6),'p95',round(score['p95'],6),
              'passed',record['passed'],flush=True)
    return out


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for name in ['cli','planes','positions','output']:arg.add_argument(name,type=Path)
    arg.add_argument('--split',choices=['development','validation'],default='development')
    a=arg.parse_args()
    a.output.mkdir()
    cameras=inventory(a.split)
    audit=json.loads((a.planes/'audit.json').read_bytes())
    archived=TRACK/f'apophis-{a.split}-audit.json'
    if archived.exists():assert audit['images']==json.loads(archived.read_bytes())['images']
    inputs={r['id']:r['planes']['SCI']['sha256'] for r in audit['images']}
    pos=json.loads((a.positions/'positions.json').read_bytes())
    assert set(pos)==set(cameras)
    metrics=json.loads((a.positions/'metrics.json').read_bytes())
    assert metrics=={k:summary(v) for k,v in pos.items()}
    for camera,item in metrics.items():
        saved=TRACK/f'apophis-{a.split}-positions.json'
        if saved.exists():
            expected=json.loads(saved.read_bytes())[camera]
            for key in ['topocentric','geocentric']:assert item[key]==expected[key]
    assert set(inputs)=={r['id'] for rows in cameras.values() for r in rows}
    files={i:(a.planes/f'{i}.fit').resolve() for i in inputs}
    def verified():
        for i,p in files.items():assert sha(p)==inputs[i]
    verified()
    result=dict(cli=sha(a.cli),trials={},failed=[])
    for k,rows in cameras.items():
        frames=pos[k]['frames']
        assert [f['id'] for f in frames]==[r['id'] for r in rows]
        for case,indices in subsets(len(rows)).items():
            subset=[frames[i] for i in indices]
            name=k+'-'+case
            trial=dict(ids=[f['id'] for f in subset],methods={})
            if any(not isinstance(f['target'],dict) for f in subset):
                trial.update(reference_failure=True)
            else:
                trial=series(a.cli.resolve(),a.output,name,subset,[files[f['id']] for f in subset])
            issues=[e for e in pos[k]['failures'] if e[0] in trial['ids']]
            trial['reference_issues']=issues
            if issues or not trial['methods'].get('utc_refined',{}).get('passed'):result['failed'].append(name)
            result['trials'][name]=trial
    verified()
    assert sha(a.cli)==result['cli']
    write(a.output,'motion',result)
    assert not result['failed'],result['failed']


if __name__=='__main__':main()
