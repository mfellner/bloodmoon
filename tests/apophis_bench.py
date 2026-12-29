"""Matched local CPU trials for the predeclared LCO motion split.

One direct process for each Blood Moon stack. Siril tracking uses per-frame
PSF on the same UTC predictions, then external .seq construction and a
second Siril process to apply and stack. This does not measure GUI tracking.
"""
import argparse
import csv
from datetime import datetime,timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import stat
import signal
import subprocess
import tempfile
import time

from astropy.io import fits
import numpy as np

import apophis_quality as quality
from apophis import inventory
from apophis_means import applied,load_inputs
from apophis_motion import assess,rate,subsets,truth
from apophis_positions import stats,summary
from standards import sha,write


def commands(paths,option):
    # Derive all intermediate PSF boxes from the supplied two-point rate
    # and actual headers. No fitted intermediate position enters the scripts.
    key,values=option.split('=')
    assert key=='--track-utc'
    dx,dy,x,y=map(float,values.split(','))
    lines=['setphot -inner=8 -outer=11 -aperture=6']
    for i,path in enumerate(paths):
        h=fits.getheader(path)
        assert h['TIMESYS']=='UTC'
        mid=datetime.fromisoformat(h['DATE-OBS'])+timedelta(seconds=h['EXPTIME']/2)
        if i==0:
            start=mid
            w,height=h['NAXIS1'],h['NAXIS2']
        assert w==h['NAXIS1'] and height==h['NAXIS2']
        step=(mid-start).total_seconds()/60
        # The selection is in integer lower-left image coordinates. Siril
        # prints the centre of pixel zero at 0.5 in the same orientation.
        u,v=round(x+step*dx),height-1-round(y+step*dy)
        assert 12<=u<w-12 and 12<=v<height-12
        lines.extend([f'load {path.name}',f'boxselect {u-12} {v-12} 25 25','psf 0'])
    return lines,height


def measure(log,height,n):
    chunks=log.split('log: Running command: psf')[1:]
    if len(chunks)!=n:return None,[]
    positions=[]
    missing=[]
    for i,chunk in enumerate(chunks):
        xy=re.findall(r'\bx0=([0-9.]+)px[^\n]*\n\s*y0=([0-9.]+)px',chunk)
        if len(xy)!=1:
            missing.append(i+1)
            continue
        x,y=map(float,xy[0])
        positions.append([x-.5,height-.5-y])
    return (None if missing else np.array(positions)),missing


def sequence(shifts):
    n=len(shifts)
    header=[f"S 'move_' 1 {n} {n} 5 0 6 0 0 0","L 1"]
    items=[f'I {i+1} 1' for i in range(n)]
    transforms=[f"R0 0 0 0 0 0 0 H 1 0 {-dx:.10f} 0 1 {dy:.10f} 0 0 1" for dx,dy in shifts]
    return '\n'.join(header+items+transforms)+'\n'


def invoke(root,exe,label,arguments,stages):
    env={**os.environ,'HOME':str(root/'home'),'LC_ALL':'C','TMPDIR':str(root/'temp')}
    # No driver thread cap on either application.
    for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
        env.pop(k,None)
    cmd=['/usr/bin/time','-l',exe,*arguments]
    begin=time.perf_counter()
    with subprocess.Popen(cmd,cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                          start_new_session=True) as p:
        try:
            output,_=p.communicate(timeout=240)
        except BaseException as e:
            # The time wrapper and its child are alone in this group.
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            p.communicate()
            if not isinstance(e,subprocess.TimeoutExpired):raise
            stages.append(dict(stage=label,seconds=time.perf_counter()-begin,timeout=True))
            return None
    wall=time.perf_counter()-begin
    log=output.decode(errors='replace')
    (root/(label+'.log')).write_bytes(output)
    rss=re.search(r'(\d+)\s+maximum resident set size',log)
    stages.append(dict(stage=label,seconds=wall,status=p.returncode,rss=int(rss[1]) if rss else None))
    if p.returncode:return None
    assert rss
    return log


def siril(root,exe,label,lines,stages):
    script=root/(label+'.ssf')
    script.write_text('\n'.join(['requires 1.4.0','set32bits',*lines])+'\n')
    log=invoke(root,exe,label,['-i',root/'run.cfg','-d',root,'-s',script],stages)
    if log is None or 'Script execution finished successfully' not in log:return None
    return log


def reduce(root,paths,option,app,exe):
    stages=[]
    result=dict(stages=stages)
    start=time.perf_counter()
    log=None
    if app=='blood':
        args=['stack','mean','average.fit']+([option] if option else [])+[p.name for p in paths]
        log=invoke(root,exe,'mean',args,stages)
    else:
        (root/'run.cfg').touch(exist_ok=False)
        apply=[]
        if option:
            script,height=commands(paths,option)
            psf=siril(root,exe,'psf',script,stages)
            if psf is not None:
                xy,missing=measure(psf,height,len(paths))
                if xy is not None:
                    result['psf']=xy.tolist()
                    (root/'move_.seq').write_text(sequence(xy-xy[0]))
                    apply.append('seqapplyreg move_ -interp=linear -framing=current')
                else:result['missing']=missing or list(range(1,len(paths)+1))
        if not option or apply:
            name='r_move_' if option else 'move_'
            log=siril(root,exe,'mean',apply+[f'stack {name} mean none -nonorm -out=average'],stages)
    result['seconds']=time.perf_counter()-start
    result['peak_rss']=max((s.get('rss') or 0 for s in stages),default=0)
    result['bytes']=sum(p.stat().st_size for p in root.rglob('*') if p.is_file() and
                        p not in paths and p.suffix!='.log' and not p.is_symlink())
    master=root/'average.fit'
    result['produced']=log is not None and master.exists()
    if not result['produced']:return result
    if app=='siril':
        result['normalizations']=log.count('Normalizing input data to our float range')
    result['master_bytes']=master.stat().st_size
    z,h=fits.getdata(master,header=True)
    assert z.ndim==2 and h['BITPIX']==-32 and np.isfinite(z).all()
    result['pixels']=sha256(z.astype('<f4',copy=False).tobytes()).hexdigest()
    result['output']=sha(master)
    return result


def scratch(root,sources,hashes):
    (root/'home').mkdir()
    (root/'temp').mkdir()
    paths=[]
    for i,(p,digest) in enumerate(zip(sources,hashes,strict=True)):
        dest=root/f'move_{i+1:05d}.fit'
        shutil.copyfile(p,dest)
        dest.chmod(stat.S_IRUSR)
        assert sha(dest)==digest
        paths.append(dest)
    return paths


def normalized(sources,root):
    # A separate matched arm safely inside [0,1] with a fixed global pedestal.
    # Never clip values or silently change the gain for a difficult frame.
    root.mkdir()
    out=[]
    errors=[]
    for src in sources:
        z,h=fits.getdata(src,header=True)
        a=((z.astype(float)+32768.)/262144.).astype('f4')
        assert np.min(a)>0 and np.max(a)<1
        errors.append(float(np.max(np.abs(a.astype(float)*262144.-32768.-z))))
        p=root/src.name
        fits.writeto(p,a,h)
        p.chmod(stat.S_IRUSR)
        out.append(p)
    return out,errors


def versions(exes,root):
    versions={}
    with tempfile.TemporaryDirectory(dir=root) as td:
        for app,exe in exes.items():
            text=subprocess.check_output([exe,'--version'],cwd=td,env={**os.environ,'HOME':td},
                                         stderr=subprocess.STDOUT,text=True,timeout=20)
            versions[app]=dict(version=re.search(r'\b(\d+\.\d+\.\d+)\b',text)[1],sha256=sha(exe))
    assert versions['siril']['version']=='1.4.6'
    return versions


def checks(a,name,frames,trial,paths):
    # Re-derive the exact inputs to both methods. This routine runs before
    # timing and validates the independent receipt, never editing an offset.
    pos,elapsed=truth(frames)
    marks=np.rint(pos[[0,-1]]).astype(int)
    velocity=rate(marks,elapsed[-1],True)
    option='--track-utc='+','.join(velocity+list(map(str,marks[0])))
    r=trial['methods']['utc_refined']
    assert trial['marks']==marks.tolist() and r['option']==option
    if r['status']==0:
        data=(a.motion/(name+'-utc_refined.csv')).read_bytes()
        expected=assess(data,pos,elapsed,'utc_minute',marks,velocity,True)
        assert r==dict(status=0,option=option,**expected)
    else:
        assert r['status']==1 and not r['passed'] and 1<=r['failed_light']<=len(paths)
    for p,frame in zip(paths,frames,strict=True):
        assert str(frame['id'])==p.stem
    return pos,option


def report_offsets(a,root,name,trial,option,paths,scaled):
    if not scaled:
        return applied(a.motion,name,trial),(a.motion/(name+'-utc_refined.csv')).read_bytes()
    # Fetch the exact scaled-input transforms in a separate untimed run.
    cmd=[a.cli.resolve(),'registration',option,*paths]
    table=subprocess.check_output(cmd,cwd=root,timeout=120)
    rows=list(csv.DictReader(table.decode('ascii').splitlines()))
    assert len(rows)==len(paths)
    offsets=np.array([[float(r[k]) for k in ('dx_px','dy_px')] for r in rows])
    assert np.isfinite(offsets).all() and (offsets[0]==0).all()
    return offsets,table


def data_frame(out,scaled,siril,tracking):
    # Direct Siril mean on unbounded float input has no reliable scale in
    # the development case. Do not assign those values physical units.
    if scaled:return out.astype(float)*262144.-32768.
    if siril and tracking:return out.astype(float)*65535.
    return out.astype(float)


def compare_run(a,root,name,trial,option,paths,pos,app,scaled,result,ideal):
    siril=app=='siril'
    z=fits.getdata(root/'average.fit')
    assert z.shape==fits.getdata(paths[0]).shape
    if option:
        if siril:
            xy=np.asarray(result['psf'])
            offsets=xy-xy[0]
            if not scaled and result['normalizations']!=len(paths):
                return dict(comparable=False,unit='unknown',track=quality.position_errors(xy,pos))
        else:
            offsets,table=report_offsets(a,root,name,trial,option,paths,scaled)
            xy=np.array([[float(r[k]) for k in ('measured_x_px','measured_y_px')]
                         for r in csv.DictReader(table.decode('ascii').splitlines())])
            np.testing.assert_allclose(xy-xy[0],offsets,atol=1.e-10,rtol=0.)
    else:offsets=np.zeros_like(pos)
    scale=65535. if siril and option and not scaled else 1.
    signed=quality.signed_mean(paths,offsets,z,scale)
    score=dict(sampling=signed,received_zero=int((z==0).sum()),received_one=int((z==1).sum()))
    if siril and not option and not scaled:
        # Keep the diagnostic even when a single scale cannot describe
        # all regions. The preconditioned test below is always separate.
        score['unit']='as_written'
        score['sampling']['scale_assumed']=scale
        score['comparable']=not signed['over_one']
        if not score['comparable']:return score
    if scaled and siril and result['normalizations']:
        return dict(comparable=False,unit='unknown')
    field=quality.profile(data_frame(z,scaled,siril,bool(option)),pos[0])
    score.update(profile=field,relative=quality.relative(field,ideal),
                 unit='SCI',comparable='refused' not in field)
    if option:
        score['track']=quality.position_errors(xy,pos)
        if not siril and not scaled:
            assert score['track']['passed']==trial['methods']['utc_refined']['passed']
    return score


def run_group(a,exes,name,trial,sources,pos,option,ideal,scaled,root):
    start=time.perf_counter()
    if scaled:paths,errors=normalized(sources,root/'scaled')
    else:paths,errors=sources,[]
    prep=time.perf_counter()-start
    hashes=[sha(p) for p in paths]
    output=dict(prepare_s=prep,max_input_rounding=max(errors,default=0),
                input_bytes=sum(p.stat().st_size for p in paths),hashes=hashes,arms={})
    if scaled:
        transformed,_=quality.reference(paths,pos-pos[0])
        converted=quality.profile(data_frame(transformed,True,False,True),pos[0])
        output['independent']=converted
        output['rounding_effect']=quality.relative(converted,ideal)
        del transformed
    # Preserve only first outputs in scratch, outside all timed intervals.
    methods=[('blood',False),('siril',False),('blood',True),('siril',True)]
    for rep in range(a.repeat):
        for app,track in (methods if rep%2==0 else reversed(methods)):
            arm=app+('_track' if track else '_mean')
            row=output['arms'].setdefault(arm,dict(runs=[]))
            with tempfile.TemporaryDirectory(dir=root) as td:
                work=Path(td)
                files=scratch(work,paths,hashes)
                result=reduce(work,files,option if track else None,app,exes[app])
                assert [sha(p) for p in files]==hashes
                if result['produced'] and 'first' not in row:
                    row['first']=rep
                    dest=root/arm
                    dest.mkdir()
                    shutil.copyfile(work/'average.fit',dest/'average.fit')
                if result['produced'] and app=='blood' and track and not scaled:
                    assert result['output']==sha(a.means/(name+'.fit'))
                row['runs'].append(result)
                print(name,'scaled' if scaled else 'raw',arm,rep+1,result['produced'],
                      round(result['seconds'],3),result['peak_rss'],flush=True)
    for arm,row in output['arms'].items():
        app,method=arm.split('_')
        good=[v for v in row['runs'] if v['produced']]
        if not good:
            row['repeatable']=False
            continue
        row['seconds']=stats([v['seconds'] for v in good])
        row['rss']=stats([v['peak_rss'] for v in good])
        row['bytes']=stats([v['bytes'] for v in good])
        row['repeatable']=bool(len(good)==a.repeat and len({v['pixels'] for v in good})==1 and
                               all(v.get('psf')==good[0].get('psf') for v in good))
        row['score']=compare_run(a,root/arm,name,trial,option if method=='track' else None,
                                 paths,pos,app,scaled,good[0],ideal)
        if scaled and row['score'].get('profile'):
            row['score']['relative_to_scaled']=quality.relative(row['score']['profile'],output['independent'])
        for v in good[1:]:
            if v.get('psf')==good[0].get('psf'):v.pop('psf',None)
    assert [sha(p) for p in paths]==hashes
    return output


def assessment(row,tracking):
    score=row.get('score',{})
    sample=score.get('sampling',{})
    tests=dict(repeated=row['repeatable'],scale=score.get('comparable',False),
               reference_samples=sample.get('over_one')==0,negative=sample.get('lost_negative')==0)
    if tracking:
        relative=score.get('relative') or {}
        tests.update(position=score.get('track',{}).get('passed',False),
                     flux=abs(relative.get('flux',2.))<=.01,
                     width=abs(relative.get('fwhm',2.))<=.02)
    return tests


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for k in ['cli','siril','planes','positions','motion','means','out']:arg.add_argument(k,type=Path)
    arg.add_argument('--split',choices=['development','validation'],default='development')
    arg.add_argument('--repeat',type=int,default=5)
    a=arg.parse_args()
    if a.repeat<1 or (a.split=='validation' and a.repeat<5):arg.error('At least five validation repetitions')
    a.out.mkdir()
    record,ids=load_inputs(a.planes,a.motion,a.cli,a.split)
    means=json.loads((a.means/'means.json').read_bytes())
    positions=json.loads((a.positions/'positions.json').read_bytes())
    metrics=json.loads((a.positions/'metrics.json').read_bytes())
    assert metrics=={k:summary(v) for k,v in positions.items()}
    assert record['cli']==means['cli']
    exes=dict(blood=a.cli.resolve(),siril=a.siril.resolve())
    result=dict(versions=versions(exes,a.out),split=a.split,trials={},failed=[],comparison_gaps=[],repeat=a.repeat)
    def verified():
        for i,digest in ids.items():assert sha(a.planes/f'{i}.fit')==digest
        for app,exe in exes.items():assert sha(exe)==result['versions'][app]['sha256']
    verified()
    for camera,rows in inventory(a.split).items():
        frames=positions[camera]['frames']
        assert [f['id'] for f in frames]==[r['id'] for r in rows]
        for case,idx in subsets(len(rows)).items():
            name=camera+'-'+case
            trial=record['trials'][name]
            report=result['trials'][name]=dict(ids=trial['ids'])
            selected=[frames[i] for i in idx]
            paths=[(a.planes/f'{f["id"]}.fit').resolve() for f in selected]
            if not trial['methods']:
                result['failed'].append(name)
                report['reference_failure']=True
                continue
            pos,option=checks(a,name,selected,trial,paths)
            report['marks']=trial['marks']
            report['option']=option
            expected=means['trials'][name]
            if 'sha256' in expected:assert sha(a.means/(name+'.fit'))==expected['sha256']
            if name in means['failed'] or name in record['failed'] or trial['reference_issues']:
                result['failed'].append(name)
            report['unstacked']=quality.unstacked(paths,pos)
            ref,_=quality.reference(paths,pos-pos[0])
            ideal=report['independent']=quality.profile(ref,pos[0])
            del ref
            for key,scaled in [('raw',False),('scaled',True)]:
                with tempfile.TemporaryDirectory(dir=a.out) as td:
                    data=run_group(a,exes,name,trial,paths,pos,option,ideal,scaled,Path(td))
                report[key]=data
                for arm,row in data['arms'].items():
                    tests=assessment(row,arm.endswith('_track'))
                    row['checks']=tests
                    failures=result['failed'] if arm.startswith('blood_') else result['comparison_gaps']
                    for check,passed in tests.items():
                        if not passed:failures.append('/'.join([name,key,arm,check]))
                verified()
            write(a.out,name,report)
    write(a.out,'comparison',result)
    if result['comparison_gaps']:print('Comparison limitations',result['comparison_gaps'],flush=True)
    assert not result['failed'],result['failed']


if __name__=='__main__':main()
