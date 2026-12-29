"""Paired one-thread timings for a public meridian flip, on read-only copies.

Run after flip.py --split all --mask. Keep the output directory private.
No original file is ever passed to either application.
"""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import json

from astropy.io import fits
import numpy as np
from scipy.spatial import cKDTree

from registered_nights import sources

SCRIPT="""requires 1.4.0
set32bits
setcpu 1
load bias_00001.fit
stack bias median -nonorm -out=bias_m
stack dark median -nonorm -out=dark_m
calibrate flat -bias=bias_m.fit
stack pp_flat median -nonorm -out=flat_m
calibrate light -dark=dark_m.fit -flat=flat_m.fit
setref pp_light 1
register pp_light -transf=similarity -interp=linear
stack r_pp_light mean 0 0 -nonorm -out=average
"""

PILOT=[0,16,48,80,112,144,176,178,192,240,272,304,352]


def sha(file):
    with file.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def write(path,values):
    with path.open('x') as out:
        json.dump(values,out,indent=2,allow_nan=False)


def stage(folder,groups,indices,hidden):
    roles=''
    files=[]
    for role,stem in [('L','light'),('B','bias'),('D','dark'),('F','flat')]:
        take=indices if role=='L' else list(range(len(groups[role])))
        for i,k in enumerate(take,1):
            src=groups[role][k]
            dest=folder/f'{stem}_{i:05}.fit'
            if hidden is not None and role=='L':
                with fits.open(src,memmap=False) as hdus:
                    a=hdus[0].data.copy()
                    for x,y in hidden[k]:
                        x,y=round(x),round(y)
                        region=a[max(0,y-16):y+17,max(0,x-16):x+17]
                        region[:]=np.median(region)
                    fits.writeto(dest,a,hdus[0].header)
            else:
                shutil.copyfile(src,dest)
                assert sha(src)==sha(dest)
            dest.chmod(0o400)
            files.append(dest)
            roles+=role
    (folder/'trial.ssf').write_text(SCRIPT)
    (folder/'trial.cfg').touch()
    return roles,files


def measured(cmd,folder,log):
    def names():
        return {p for p in folder.rglob('*') if p.is_file()}
    before=names()
    t=time.monotonic()
    with log.open('xb') as f:
        p=subprocess.run(['/usr/bin/time','-l',*cmd],cwd=folder,stdout=f,
                         stderr=subprocess.STDOUT,timeout=600)
    elapsed=time.monotonic()-t
    after=names()-before
    text=log.read_text(errors='replace')
    stats=dict(seconds=elapsed,peak_rss=int(re.findall(r'(\d+)\s+maximum resident set size',text)[-1]),
               generated_bytes=sum(f.stat().st_size for f in after),generated_files=len(after),
               allocated_bytes=sum(f.stat().st_blocks*512 for f in after),exit=p.returncode)
    if cmd[0].name=='siril-cli':
        stats.update(negative_warnings=text.count('many negative pixels'),
                     registered=len(list(folder.glob('r_pp_light_*.fit'))))
    return stats


def models(csv_path,seq_path,height=1288):
    with csv_path.open() as f:
        rows=list(csv.DictReader(f))
    mapping=[]
    for row in rows:
        a,b,x,y=[float(row[k]) for k in ('a','b','dx_px','dy_px')]
        mapping.append([[a,-b,x],[b,a,y],[0.,0.,1.]])
    # Siril stores forward transforms with y down. FITS reads storage order.
    z=np.array([[1.,0.,0.],[0.,-1.,height-1.],[0.,0.,1.]])
    series=[]
    lines=seq_path.read_text().splitlines()
    selection=[int(line.split()[2]) for line in lines if line.startswith('I ')]
    assert len(mapping)==len(selection) and selection[0] and set(selection)<={0,1}
    for line in lines:
        if line.startswith('R0 '):
            h=np.array(line.split(' H ')[1].split(),dtype='f8').reshape(3,3)
            if not selection[len(series)]:
                series.append(np.full((3,3),np.nan))
            else:
                series.append(z@np.linalg.inv(h)@z)
    assert len(mapping)==len(series)
    assert np.allclose(mapping[0],np.eye(3)) and np.allclose(series[0],np.eye(3))
    return dict(blood=np.array(mapping),siril=np.array(series))


def distribution(x):
    return dict(n=len(x),median=float(np.median(x)),p95=float(np.percentile(x,95)),
                rms=float(np.mean(np.square(x))**0.5),maximum=float(max(x)))


def coordinates(folder,indices,spots):
    maps=models(folder/'calibrated.csv',folder/'pp_light_.seq')
    shared=np.isfinite(maps['siril'][:,0,0])
    kept=spots[np.isin(spots[:,0],np.array(indices)[shared])]
    j=np.array([indices.index(int(i)) for i in kept[:,0]])
    xy=np.column_stack([kept[:,1:3],np.ones(len(kept))])
    result={'omitted_indices':np.array(indices)[~shared].tolist(),'matched_stacks':bool(shared.all())}
    for key,m in maps.items():
        assert len(m)==len(indices)
        assert np.all((m[shared,0,0]<0)==(np.array(indices)[shared]>177))
        measured=np.einsum('ijk,ik->ij',m[j],xy)[:,:2]
        errors=np.linalg.norm(measured-kept[:,3:5],axis=1)
        result[key]={}
        for label,valid in [('all',np.ones(len(j),bool)),('before',kept[:,0]<177),
                            ('after',kept[:,0]>177),('corners',kept[:,6]==1)]:
            result[key][label]=distribution(errors[valid])
        np.savetxt(folder/(key+'-errors.csv'),np.column_stack([kept[:,:5],errors,kept[:,6]]),
                   delimiter=',',header='light_index,x,y,u,v,residual,corner',comments='')
    return result


def omitted(cli,folder,groups,indices,hidden,excluded):
    from flip import guides

    def median(key):
        return np.median([fits.getdata(f).astype('f4') for f in groups[key]],axis=0)

    dark=median('D')
    flat=median('F')-median('B')
    gain=(flat.astype('f8')/flat.mean(dtype='f8')).astype('f4')
    check=folder/'detector-corrected.fit'
    for i,k in enumerate(indices,1):
        if k in excluded:
            continue
        table=folder/f'cache/pp_light_{i:05}.lst'
        xy=np.loadtxt(table,usecols=(5,6),ndmin=2)
        xy[:,1]=1287-xy[:,1]
        pixels=fits.getdata(folder/f'light_{i:05}.fit').astype('f4')
        fits.writeto(check,(pixels-dark)/gain)
        centres=guides(cli,check)
        check.unlink()
        for points in (xy,centres):
            assert len(points)>=3
            if len(hidden[k]):
                assert cKDTree(points).query(hidden[k])[0].min()>15,(i,k)


def flat_scales(flat):
    # Siril 1.4.6 places the thirds selection from the top of the image.
    y,x=np.array(flat.shape)//3
    return dict(whole=float(flat.mean(dtype='f8')),
                center=float(flat[::-1][y:2*y,x:2*x].mean(dtype='f8')))


def check_scale(folder):
    def calibrated(name):
        return fits.getdata(folder/name).astype('f8')*65535.
    flat=calibrated('flat_m.fit')
    scales=flat_scales(flat)
    difference=fits.getdata(folder/'light_00001.fit').astype('f8')-calibrated('dark_m.fit')
    pp=calibrated('pp_light_00001.fit')
    valid=difference>80
    applied=np.median(pp[valid]*flat[valid]/difference[valid])
    predicted=difference*scales['center']/flat
    assert np.isfinite(predicted).all() and abs(applied-scales['center'])<0.01
    return dict(**scales,observed=float(applied),maximum_abs=float(np.max(abs(predicted-pp))),
                negative=int(np.sum(pp<0)))


def compare(args,groups,spots,indices,trial):
    out=args.work/str(trial)
    out.mkdir()
    hidden=None
    if args.mask:
        hidden={i:spots[spots[:,0]==i,3:5] for i in indices}
        hidden[0]=np.unique(spots[:,1:3],axis=0)
        assert len(hidden[0])==14
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        folder=Path(tmp)
        roles,files=stage(folder,groups,indices,hidden)
        prior=[sha(p) for p in files]
        commands={
            'blood':[args.cli,'calibrate',roles,'mean','blood.fit','--similarity',*files],
            'siril':[args.siril,'-d',folder,'-i',folder/'trial.cfg','-s',folder/'trial.ssf']}
        records={}
        for name in (['blood','siril'] if trial%2==0 else ['siril','blood']):
            stats=measured(commands[name],folder,out/(name+'.log'))
            records[name]=stats
            write(out/(name+'.json'),stats)
            print(trial,name,stats,flush=True)
        assert prior==[sha(p) for p in files]
        for name in ['pp_light_.seq','trial.ssf','blood.fit','average.fit']:
            if (folder/name).is_file():
                shutil.copyfile(folder/name,out/name)
        assert all(r['exit']==0 for r in records.values())
        if trial==0:
            write(out/'flat.json',check_scale(folder))
            with (out/'calibrated.csv').open('xb') as f:
                subprocess.run([args.cli,'registration','similarity','--roles='+roles,*files],
                               cwd=folder,stdout=f,check=True,timeout=300)
            metrics=coordinates(out,indices,spots)
            assert len(metrics['omitted_indices'])==len(indices)-records['siril']['registered']
            write(out/'geometry.json',metrics)
            print(metrics,flush=True)
            if args.mask:
                # A center on either side would invalidate this holdout.
                omitted(args.cli,folder,groups,indices,hidden,metrics['omitted_indices'])
                print('Confirmed both guide lists excluded the masked apertures')
        else:
            for file in ('blood.fit','average.fit'):
                assert np.array_equal(fits.getdata(args.work/'0'/file),fits.getdata(out/file))
        return records['siril']['registered']==len(indices)


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    p=argparse.ArgumentParser()
    for k in ['cli','siril','raw','validation','work']:
        p.add_argument(k,type=Path)
    p.add_argument('--split',choices=['pilot','all','common'],required=True)
    p.add_argument('--trials',type=int,choices=range(1,7),required=True)
    p.add_argument('--mask',action='store_true')
    args=p.parse_args()
    for key in ['cli','siril','raw','validation']:
        setattr(args,key,getattr(args,key).resolve(strict=True))
    args.work=args.work.resolve()
    args.work.mkdir()
    groups=sources('holomon',args.raw)
    assert len(groups['L'])==353 and groups['L'][177].name=='hatp16b-275.fit'
    spots=np.loadtxt(args.validation,delimiter=',',skiprows=1)
    assert spots.shape==(3224,7)
    indices=PILOT if args.split=='pilot' else [k for k in range(353) if k!=177]
    if args.split=='common':
        # The 1-based positions 13,16,66,116 failed in both full runs.
        # This secondary benchmark feeds both tools the same surviving set.
        indices=[k for k in indices if k not in (12,15,65,115)]
        assert len(indices)==348
    write(args.work/'inputs.json',dict(cli=sha(args.cli),siril=sha(args.siril),
          validation=sha(args.validation),runner=sha(Path(__file__)),split=args.split,
          trials=args.trials,mask=args.mask,indices=indices))
    complete=[compare(args,groups,spots,indices,k) for k in range(args.trials)]
    sources('holomon',args.raw)
    assert all(complete), 'Incomplete alignment. Do not compare unequal stacks.'


if __name__=='__main__':
    main()
