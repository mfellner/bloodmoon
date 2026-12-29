"""Cross-check every output pixel and fail-closed paths for Joint stars."""
import argparse
from pathlib import Path
import subprocess
import warnings

from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS
import numpy as np

import field
from field_stack import run
import joint_sequence as js
import omega
import passband

FLAG='--joint-field'


def expected(paths,summary):
    # Evaluate chunks of absolute detector coordinates using the independent
    # constrained sinc solve. Cast once per light before reducing in float64.
    first=fits.getdata(paths[0])
    h,w=first.shape[-2:]
    total=first.reshape((-1,h,w)).astype(float)
    count=np.ones((h,w),dtype='i4')
    for row,path in zip(summary[1:],paths[1:],strict=True):
        image=fits.getdata(path).reshape(total.shape)
        for start in range(0,h,64):
            y,x=np.mgrid[start:min(h,start+64),:w]
            p=np.column_stack([x.ravel(),y.ravel()]).astype(float)
            z=js.design(p)@js.coeff(row)
            valid=((z>=-1e-6)&(z<=[w-1+1e-6,h-1+1e-6])).all(1)
            if not valid.any():continue
            u,v=z[valid].clip([0.,0.],[w-1,h-1]).T
            i,j=u.astype(int),v.astype(int)
            wx,wy=passband.weights(u-i),passband.weights(v-j)
            rows=(j[:,None]+np.arange(-3,5)).clip(0,h-1)
            cols=(i[:,None]+np.arange(-3,5)).clip(0,w-1)
            loc=(y.ravel()[valid],x.ravel()[valid])
            count[loc]+=1
            for src,dst in zip(image,total,strict=True):
                acc=np.zeros(len(u))
                for k in range(8):
                    acc+=wy[:,k]*(wx*src[rows[:,k,None],cols]).sum(axis=1)
                dst[loc]+=acc.astype('f4')
    return (total/count).astype('f4').reshape(first.shape),count


def check(cli,paths,work,extra=False,real=False):
    work.mkdir()
    original=[omega.sha(p) for p in paths]
    summary=js.report(cli,'joint-field',paths)
    result=work/'joint.fit'
    time,rss=run(cli,'stack','mean',result,FLAG,*paths)
    data,head=fits.getdata(result,header=True)
    assert head['BMGRID']=='PROCESSED' and not WCS(head).has_celestial
    assert np.isfinite(data).all()
    predicted,count=expected(paths,summary)
    np.testing.assert_array_equal(data[...,count==1],fits.getdata(paths[0])[...,count==1])
    np.testing.assert_array_max_ulp(predicted,data.astype('f4'),maxulp=1)
    print(work.name,'s',time,'RSS',rss,'pixels',data.size,'unique support',np.unique(count,return_counts=True),
          'different',int((predicted!=data).sum()),flush=True)
    if real:
        assert summary[1]['model']=='optical-cubic'
        for index in (0,1):
            inputs=paths.copy()
            inputs[index]=inputs[index].with_name('solved.fit')
            mixed=work/f'solved{index}.fit'
            run(cli,'stack','mean',mixed,FLAG,*inputs)
            image,h=fits.getdata(mixed,header=True)
            np.testing.assert_array_equal(image,data)
            w=WCS(h)
            assert w.has_celestial==(index==0)
            if index==0:
                ref=WCS(fits.getheader(inputs[0]))
                grid=np.array([[0,0],[512,304],[1013,1013]],float)
                np.testing.assert_allclose(w.all_pix2world(grid,0),ref.all_pix2world(grid,0),rtol=0,atol=1e-10)
    if extra:
        cp=work/'joint.bmresume'
        for i in [1,2]:
            target=work/f'replayed-{i}.fit'
            run(cli,'resume','mean',cp,target,FLAG,*paths)
            assert omega.sha(result)==omega.sha(target)
        failed=work/'unexpected.fit'
        snapshot=omega.sha(cp)
        for option in ('--star-field','--field','--align'):
            run(cli,'resume','mean',cp,failed,option,*paths,ok=False)
            assert not failed.exists() and omega.sha(cp)==snapshot
        disposable=work/'changed.fit'
        frame=fits.getdata(paths[-1]).copy()
        frame.flat[0]+=1
        fits.writeto(disposable,frame)
        run(cli,'resume','mean',cp,failed,FLAG,*paths[:-1],disposable,ok=False)
        assert not failed.exists() and omega.sha(cp)==snapshot
        recipe=work/'identity.txt'
        recipe.write_text('mirror\nmirror\n')
        for mode in ('mean','median','weighted','sigma','rejection'):
            memory=work/(mode+'-memory.fit')
            disk=work/(mode+'-disk.fit')
            run(cli,'stack',mode,memory,FLAG,'@'+str(recipe),*paths)
            run(cli,'stack',mode,disk,FLAG,*paths)
            np.testing.assert_array_equal(fits.getdata(memory),fits.getdata(disk))
            if mode=='mean':np.testing.assert_array_equal(fits.getdata(memory),data)
        dark=work/'dark.fit'
        fits.writeto(dark,np.zeros_like(frame))
        roles='D'+'L'*len(paths)
        for mode in ('mean','weighted'):
            target=work/('corrected-'+mode+'.fit')
            run(cli,'calibrate',roles,mode,target,FLAG,dark,*paths)
            np.testing.assert_array_equal(fits.getdata(target),fits.getdata(work/(mode+'-disk.fit')))
        assert js.report(cli,'joint-field',['--roles='+roles,dark,*paths])==summary
        # A nonzero structured dark changes both the fit and the master.
        y,x=np.indices(frame.shape)
        bias=(.125*x+.25*y).astype('f4')
        structured=work/'structure.fit'
        fits.writeto(structured,bias)
        corrected=[]
        for i,p in enumerate(paths):
            path=work/f'corrected-{i}.fit'
            fits.writeto(path,fits.getdata(p)-bias)
            corrected.append(path)
        a,b=work/'premade.fit',work/'calibrated.fit'
        run(cli,'stack','mean',a,FLAG,*corrected)
        run(cli,'calibrate','LDLL','mean',b,FLAG,paths[0],structured,*paths[1:])
        assert js.report(cli,'joint-field',['--roles=LDLL',paths[0],structured,*paths[1:]])==js.report(cli,'joint-field',corrected)
        np.testing.assert_array_equal(fits.getdata(a),fits.getdata(b))
        assert not np.array_equal(fits.getdata(a),data)
        saved=omega.sha(result)
        run(cli,'stack','mean',result,FLAG,*paths,ok=False)
        assert omega.sha(result)==saved
        run(cli,'stack','drizzle',failed,FLAG,*paths,ok=False)
        run(cli,'stack','mean',failed,FLAG,*paths[:2],ok=False)
        run(cli,'stack','mean',failed,FLAG,*paths,dark,ok=False)
        run(cli,'calibrate','LLD','mean',failed,FLAG,*paths[:2],dark,ok=False)
        assert not failed.exists()
        assert subprocess.run([cli,'info',result],capture_output=True,timeout=10).returncode==0
        print('Disk, memory, corrected reports, weights, checkpoints, bad data and reopen passed',flush=True)
    assert original==[omega.sha(p) for p in paths]


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('out',type=Path)
    arg.add_argument('--omega',type=Path)
    a=arg.parse_args()
    cli=a.cli.resolve(strict=True)
    a.out.mkdir()
    images=js.synthetic(a.out)
    check(cli,images[:3],a.out/'bridge',extra=True)
    check(cli,[images[k] for k in (0,2,1)],a.out/'reverse')
    js.controls(cli,a.out,images)
    check(cli,[a.out/f'rgb-{i}.fit' for i in range(8)],a.out/'green')
    if a.omega:
        names=[field.DEVELOPMENT[0][0]]+[p[1] for p in field.DEVELOPMENT]
        paths=[a.omega/k/'input.fit' for k in names]
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',FITSFixedWarning)
            check(cli,paths,a.out/'hubble',real=True)


if __name__=='__main__':
    main()
