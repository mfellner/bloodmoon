"""Audit signed layers, noise and spatial blur on the locked Tarantula visits."""
import argparse
import json
from pathlib import Path
import subprocess

from astropy.io import fits
import numpy as np

from apophis_means import ulps
from tarantula import audit, selection, sha, write, DIGEST
from tarantula_noise import noise, profiles
from tarantula_signal import background, differential, signals

LAYERS = {'denoise':'denoise=0.5','stars':'stars=1','starless':'starless=1',
          'starmask':'starmask=0.5','range':'range=0.5'}
BAD = ['deconv=3,auto','deconv=3,2.5','deconv=3,50']


def process(cli,root,z):
    root.mkdir()
    def run(*args,required=True):
        return subprocess.run([cli,*args],check=required,capture_output=True,text=True,cwd=root,timeout=120)
    source = root/'input.fit'
    fits.writeto(source,z.astype('f4'),fits.Header({'BUNIT':'ELECTRONS/S','ROWORDER':'TOP-DOWN'}))
    source.chmod(0o400)
    before = sha(source)
    np.testing.assert_array_equal(fits.getdata(source),z)
    images = dict(input=z)
    for name,expr in LAYERS.items():
        path = root/(name+'.fit')
        run('process',source,path,expr)
        images[name],h = fits.getdata(path,header=True)
        assert h['BITPIX']==-32 and images[name].shape==z.shape and np.isfinite(images[name]).all()
        if name in ('range','starmask'):
            assert 0.<=images[name].min()<=images[name].max()<=1.
    run('process','starless.fit','sum.fit','add=stars.fit')
    combined = fits.getdata(root/'sum.fit')
    np.testing.assert_array_equal(combined,images['stars']+images['starless'])
    distance = ulps(z,combined)
    prior = {k:sha(root/(k+'.fit')) for k in (*images,'sum')}
    refusals = []
    for expr in BAD:
        p = run('process',source,'unsafe.fit',expr,required=False)
        assert p.returncode==1 and p.stderr.strip() and not (root/'unsafe.fit').exists()
        refusals.append(dict(expr=expr,message=p.stderr.strip()))
    assert sha(source)==before
    for name in prior:
        assert sha(root/(name+'.fit'))==prior[name]
    return images,dict(sha256=prior,negatives=int((z<0).sum()),samples=int(z.size),
                       changed=int((distance>0).sum()),worst=int(distance.max()),
                       outside=int((distance>2).sum()),refusals=refusals)


def evaluate(cli,root,z,err,dq):
    assert z.dtype.kind=='f' and z.dtype.itemsize==4 and (z<0).any()
    assert z.shape==err.shape==dq.shape and np.isfinite(z).all() and np.isfinite(err).all()
    root.mkdir()
    added,rows = signals(z,err,dq)
    original,base = process(cli,root/'original',z)
    injected,with_stars = process(cli,root/'added',added)
    source = root/'original/input.fit'
    def read(*args):
        return subprocess.run([cli,*args],cwd=root,text=True,capture_output=True,timeout=120)
    result = read('noise',source)
    result.check_returncode()
    noise_report = noise(z,err,dq,result.stdout)
    p = read('psf',source,'--csv')
    if p.returncode==0:
        widths = profiles(z,dq,p.stdout)
    else:
        assert p.returncode==1 and p.stderr.strip()
        widths = dict(accepted=0,failed=0,positions=[],missing=p.stderr.strip())
    sky = background(original,err,dq)
    paired = differential(original,injected,rows)
    sample = paired['all']
    low = sky['low']['all']
    checks = dict(noise=noise_report['agrees'],
                  profile=widths['accepted']>=3 and not widths['failed'] and bool(widths.get('rank')==3),
                  flux=abs(sample['linear_bias']['estimate'])<=.01,
                  width=not sample['missing_width'] and abs(sample['width_ratio']['estimate']-1.)<=.02,
                  sky=low['denoise']<low['input'],recombine=max(base['worst'],with_stars['worst'])<=2)
    print(root.name,checks,'flux',sample['linear_bias']['estimate'],
          'width',sample['width_ratio'],'RMS ratio',low['denoise']/low['input'],
          'ULPs',base['worst'],with_stars['worst'],'profiles',widths['accepted'],widths.get('worst'),
          flush=True)
    return dict(checks=checks,original=base,added=with_stars,noise=noise_report,psf=widths,
                sky=sky,paired=paired)


def measure(cli,cache,split,root):
    root.mkdir()
    rows = json.loads((cache/(split+'.json')).read_bytes())
    report = dict(split=split,plan=DIGEST,cli=sha(cli),inputs=rows,images=[],
                  scripts={s:sha(Path(__file__).with_name(s+'.py')) for s in
                           ('tarantula_detail','tarantula_noise','tarantula_signal','dslr_quality','apophis_means')})
    for row,expected in zip(selection(split),rows,strict=True):
        path = cache/(row['id']+'_flt.fits')
        assert audit(path,row)==expected and not path.stat().st_mode & 0o222
        with fits.open(path) as hd:
            data = [hd[key].data.astype(dtype) for key,dtype in
                    (('SCI','f4'),('ERR','f8'),('DQ','i8'))]
        target = root/row['id']
        r = evaluate(cli,target,*data)
        assert audit(path,row)==expected
        write(target/'measurement.json',r)
        report['images'].append(dict(id=row['id'],**r))
    assert sha(cli)==report['cli']
    write(root/'report.json',report)
    assert all(all(r['checks'].values()) for r in report['images']), 'Record all failed metrics and stop'


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('cache',type=Path)
    arg.add_argument('split',choices=['development','validation'])
    arg.add_argument('out',type=Path)
    a=arg.parse_args()
    measure(a.cli.resolve(),a.cache.resolve(),a.split,a.out.resolve())
