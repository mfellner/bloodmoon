"""Measure registered HST means against Siril and an independent WCS solution."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import warnings

from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS
import numpy as np
from scipy import ndimage

import field
import field_stack
import omega

SCRIPT="""requires 1.4.0
set32bits
setcpu 1
load field_00001.fit
setref field 1
register field -transf=homography -disto=image -interp=cubic -noclamp
stack r_field rej 3 3 -nonorm -out=average
"""


def measure(cmd,folder):
    p=subprocess.run(['/usr/bin/time','-l',*cmd],cwd=folder,capture_output=True,timeout=60)
    log=p.stdout.decode(errors='replace')+p.stderr.decode(errors='replace')
    (folder/'trial.log').write_text(log)
    seconds=float(re.findall(r'([.0-9]+) real',log)[-1])
    rss=int(re.findall(r'(\d+)\s+maximum resident set size',log)[-1])
    if p.returncode:
        if 'Light 2 · No reliable star signal.' in log and not (folder/'blood.fit').exists():
            return dict(success=False,seconds=seconds,bytes=rss,reason='No registration')
        if 'Cannot perform star matching' in log and 'No image was registered' in log:
            return dict(success=False,seconds=seconds,bytes=rss,reason='No registration')
        raise RuntimeError('Unexpected CLI failure, see trial.log')
    return dict(success=True,seconds=seconds,bytes=rss)


def one(cli,siril,pair,folder,reverse,mode):
    folder.mkdir()
    paths=[]
    for k,src in enumerate(pair,1):
        p=folder/f'field_{k:05}.fit'
        shutil.copyfile(src,p)
        p.chmod(0o400)
        paths.append(p)
    before=[omega.sha(p) for p in paths]
    assert before==[omega.sha(p) for p in pair]
    (folder/'local.cfg').touch()
    script=SCRIPT if mode=='sip' else SCRIPT.replace(' -disto=image','')
    if mode=='joint':
        assert len(paths)>2
        script=script.replace('rej 3 3','mean none')
    (folder/'compare.ssf').write_text(script)
    option={'stars':'--star-field','joint':'--joint-field'}.get(mode,'--field')
    ours=[cli,'stack','mean','blood.fit',option,*paths]
    theirs=[siril,'-d',folder,'-i',folder/'local.cfg','-s',folder/'compare.ssf']
    result={}
    for name in (['siril','blood'] if reverse else ['blood','siril']):
        is_siril=name=='siril'
        prior={p.name for p in folder.iterdir()}
        measure_result=measure(theirs if is_siril else ours,folder)
        log=folder/'trial.log'
        if is_siril:
            text=log.read_text()
            assert ('Distortion data is valid and will be used' in text)==(mode=='sip')
            if measure_result['success']:
                assert re.search(rf'\b{len(paths)} images have been stacked',text), 'Incomplete stack'
                assert 'Pixel rejection in channel #0: 0.000% - 0.000%' in text
                if mode=='joint':
                    assert 'Not using rejection for stacking' in text
                    for label,setting in [('Pixel combination','average'),('Input normalization','none'),
                                          ('Output normalization','disabled'),('Pixel rejection','none')]:
                        assert re.search(label+r' [ .]+ '+setting+r'\b',text)
        log.rename(folder/(name+'.log'))
        assert before==[omega.sha(p) for p in paths]
        generated=[p for p in folder.iterdir() if p.name not in prior and not p.name.endswith('.log')]
        measure_result['retained_bytes']=sum(p.stat().st_size for p in generated)
        if measure_result['success']:
            out=folder/('average.fit' if is_siril else 'blood.fit')
            pix=fits.getdata(out)
            assert pix.shape==(1014,1014) and np.isfinite(pix).all()
            measure_result.update(pixels=hashlib.sha256(pix.astype('>f4').tobytes()).hexdigest(),
                                  low=float(pix.min()),high=float(pix.max()),zeros=int((pix==0).sum()))
        result[name]=measure_result
    return result


def independent_wcs(a,b):
    # Independently map every reference center through wcslib. Resample
    # only the second image with an interpolating cubic B-spline.
    source,guide=(WCS(fits.getheader(p)) for p in (a,b))
    x,y=(fits.getdata(p).astype(float) for p in (a,b))
    out=x.copy()
    for start in range(0,len(x),64):
        stripe=out[start:start+64]
        i,j=np.indices(stripe.shape)
        sky=source.all_pix2world(j,i+start,0)
        u,v=guide.all_world2pix(*sky,0,tolerance=1e-10,maxiter=100)
        valid=(u>=0)&(v>=0)&(u<=1013)&(v<=1013)
        warp=ndimage.map_coordinates(y,[v,u],order=3,mode='nearest')
        stripe[valid]=(stripe[valid]+warp[valid])*.5
    return out


def evaluate(cli,root,a,b,folder,matched,stars=False):
    images=[root/key/'input.fit' for key in (a,b)]
    rows,_,_=field.table(cli,'star-pairs' if stars else 'pairs',*images)
    xy,uv=[np.array([[float(r[k]) for k in cols] for r in rows]) for cols in [('x','y'),('u','v')]]
    points,q=field_stack.external_points(root,a,b,xy,uv,stars)
    solved=[root/key/'solved.fit' for key in (a,b)] if stars else images
    if stars:
        for copy,original in zip(images,solved):
            assert not WCS(fits.getheader(copy)).has_celestial
            np.testing.assert_array_equal(fits.getdata(copy),fits.getdata(original))
    origin=WCS(fits.getheader(solved[0]))
    blood=fits.getdata(folder/'blood.fit')
    control=independent_wcs(*solved)
    arrays={'blood':(blood,points),'wcslib':(control,points)}
    if matched:
        raw,h=fits.getdata(folder/'average.fit',header=True)
        if stars:
            # With no supplied plate, evaluate on the fixed reference grid.
            assert not WCS(h).has_celestial
        else:
            s=WCS(h)
            coords=s.all_world2pix(origin.all_pix2world(points,0),0)
            arrays['siril_wcs']=(raw.astype(float)*65535,coords)
            print('Predicted coordinate shift median',float(np.median(np.linalg.norm(coords-points,axis=1))))
        arrays['siril_pixel']=(raw.astype(float)*65535,points)
        native=fits.getdata(images[0]).astype(float)
        exported=fits.getdata(folder/'r_field_00001.fit').astype(float)*65535
        delta=np.abs(native-exported)
        print('Reference p99.9 sample difference',float(np.percentile(delta,99.9)))
    inside=lambda x:(x.min(axis=1)>16)&(x.max(axis=1)<997)
    mask=inside(q)
    for _,pos in arrays.values():
        mask&=inside(pos)
    assert mask.sum()>=100
    data={name:field_stack.stars(array,pos[mask]) for name,(array,pos) in arrays.items()}
    f,g=[field_stack.stars(fits.getdata(path),pos[mask])[0] for path,pos in zip(images,[points,q])]
    valid=(f>0)&(g>0)
    assert valid.sum()>=100
    widths={key:field_stack.widths(values[3]) for key,values in data.items()}
    draw=np.random.default_rng(42).integers(valid.sum(),size=(2000,valid.sum()))
    result={}
    for name,(flux,snr,sky,_) in data.items():
        # Keep a reference comparison even when an external engine has
        # too few usable widths. Never report widths below the threshold.
        both=np.isfinite(widths[name])&np.isfinite(widths['blood'])
        paired=int(both.sum())
        diff=(data['blood'][1]-snr)[valid]
        ci=np.percentile(np.median(diff[draw],axis=1),[2.5,97.5])
        result[name]=dict(stars=int(valid.sum()),nwidth=paired,
                          blood_snr_gain_95=np.round(ci,3).tolist(),
                          flux=round(float(np.median((2*flux/(f+g))[valid])),6),
                          snr=round(float(np.median(snr[valid])),3),
                          scatter=round(float(np.median(sky[valid])),4),
                          fwhm=round(float(np.median(widths[name][both])),4) if paired>=50 else None,
                          paired_blood=round(float(np.median(widths['blood'][both])),4) if paired>=50 else None)
        if stars:
            # Decide with full precision. Keep incomplete comparisons separate
            # from an actual regression on a common set of stars.
            checks=dict(width_count=paired>=50,snr=bool(ci[1]>=0))
            if name=='blood':
                checks['aperture']=bool(abs(np.median((2*flux/(f+g))[valid])-1)<=.01)
            if name=='wcslib':
                checks['resolution']=paired>=50 and bool(
                    np.median(widths['blood'][both])<=1.02*np.median(widths[name][both]))
            result[name]['checks']=checks
        if paired<50:
            print('FAILED width threshold',name,paired,flush=True)
    return result


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for key in ('cli','siril','observations','work'):
        arg.add_argument(key,type=Path)
    arg.add_argument('--split',choices=['development','validation'],required=True)
    arg.add_argument('--mode',choices=['sip','plain','stars'],required=True)
    arg.add_argument('--trials',type=int,default=5)
    arg.add_argument('--evaluate-only',action='store_true')
    args=arg.parse_args()
    cli,siril=(v.resolve(strict=True) for v in [args.cli,args.siril])
    root=args.observations.resolve() if args.mode=='stars' else args.observations.resolve()/args.split
    folder=args.work.resolve()/args.split
    if not args.evaluate_only:
        folder.mkdir(parents=True)
    assert args.trials>=1
    print('CLI',omega.sha(cli),'Siril',omega.sha(siril),'test',omega.sha(__file__))
    pairs=field.DEVELOPMENT if args.split=='development' else field.VALIDATION
    failed=[]
    quality=[]
    for i,(a,b) in enumerate(pairs):
        target=folder/f'{i+1}'
        if not args.evaluate_only:
            target.mkdir()
            paths=[root/key/'input.fit' for key in (a,b)]
            for k in range(args.trials):
                trial=one(cli,siril,paths,target/str(k),bool((k+i)%2),args.mode)
                (target/f'{k}.json').write_text(json.dumps(trial))
        trials=[json.loads((target/f'{k}.json').read_text()) for k in range(args.trials)]
        for app in ('blood','siril'):
            results=[t[app] for t in trials]
            assert len({r.get('pixels') for r in results})==1
            timing=[r['seconds'] for r in results]
            print(a,b,app,sum(r['success'] for r in results),[min(timing),float(np.median(timing)),max(timing)],
                  'peak',max(r['bytes'] for r in results),'retained',max(r['retained_bytes'] for r in results),flush=True)
        assert all(t['blood']['success'] for t in trials)
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',FITSFixedWarning)
            metrics=evaluate(cli,root,a,b,target/'0',trials[0]['siril']['success'],args.mode=='stars')
        (target/'statistics.json').write_text(json.dumps(metrics))
        print(metrics,flush=True)
        if not trials[0]['siril']['success'] or any(row['fwhm'] is None for row in metrics.values()):
            failed.append(i+1)
        for name,row in metrics.items():
            for check,passed in row.get('checks',{}).items():
                if not passed:
                    quality.append((i+1,name,check))
    if failed or quality:
        raise AssertionError(f'Incomplete Siril comparisons for pairs {failed}, failed measurements {quality}')


if __name__=='__main__':
    main()
