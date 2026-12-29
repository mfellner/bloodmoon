"""Cross-check a native DSLR candidate against the locked independent field reconstruction."""
import argparse
import hashlib
from pathlib import Path
import subprocess

from astropy.io import fits
import numpy as np

from apophis_means import ulps
from registered_color_field import (checked, compare, metrics, night, quality, read, read_report,
                                    reconstruct, ROOT, sha, write)


def digest(z):
    return hashlib.sha256(z.astype('<f4',copy=False).tobytes()).hexdigest()


def predict(case, frozen):
    z = reconstruct(checked(case),read_report(case/'registration.csv',44))
    assert digest(z) == frozen['pixels']
    with (case/'predicted.npy').open('xb') as f:
        np.save(f,z)


def build(cli, case, run, frozen):
    groups = checked(case)
    files = night.paths(groups)
    roles = night.roles(groups)
    run.mkdir()
    with (run/'registration.csv').open('xb') as f:
        subprocess.run([cli,'registration','similarity','--roles='+roles,*files],
                       stdout=f,cwd=run,check=True,timeout=1200)
    assert sha(run/'registration.csv') == frozen['transforms']
    print('44 registration rows unchanged',flush=True)
    master = run/'average.fit'
    subprocess.run([cli,'calibrate',roles,'mean',master,'--similarity',*files],
                   cwd=run,check=True,timeout=3600)
    subprocess.run([cli,'info',master],cwd=run,check=True,timeout=120,stdout=subprocess.DEVNULL)
    assert checked(case) == groups
    write(run/'built.json',dict(cli=sha(cli),output=sha(master)))
    print('Input hashes unchanged and master reopened',flush=True)


def check(cli,case,lab,run,frozen):
    stamp = read(run/'built.json')
    assert stamp == dict(cli=sha(cli),output=sha(run/'average.fit'))
    assert sha(run/'registration.csv') == frozen['transforms']
    reference = np.load(case/'predicted.npy',mmap_mode='r')
    assert digest(reference) == frozen['pixels']
    signed, head = fits.getdata(run/'average.fit',header=True)
    assert head['ROWORDER']=='TOP-DOWN' and 'BAYERPAT' not in head
    assert signed.shape==reference.shape==(3,3744,5616) and np.isfinite(signed).all()
    worst = different = rejected = 0
    for a,b in zip(signed,reference,strict=True):
        for i in range(0,len(a),128):
            delta = ulps(a[i:i+128],b[i:i+128])
            worst = max(worst,int(delta.max()))
            different += int(np.count_nonzero(delta))
            rejected += int(np.count_nonzero(delta>1))
    print('Highest ULP distance, changed, outside limit:',worst,different,rejected,flush=True)
    study = lab/'rotation'
    assert sha(study/'quality.json')==frozen['previous']
    assert sha(study/'blood-apertures.csv')==frozen['stars']
    assert sha(study/'positions.csv')==frozen['positions']
    siril = lab/'pairs/warm/siril'
    assert sha(siril/'average.fit')==read(siril/'result.json')['sha256']
    points,truth,blank,scales = quality.independent(checked(case),study)
    np.testing.assert_array_equal(np.loadtxt(study/'blood-apertures.csv',delimiter=',',skiprows=1)[:,:5],
                                  np.column_stack((points,truth)))
    assert scales == read(study/'quality.json')['reference']
    control = quality.load(siril/'average.fit').astype('f8')*(65535.*scales['whole']/scales['center'])
    result = compare(metrics(signed.astype('f8'),points,blank,truth),metrics(control,points,blank,truth))
    result.update(**stamp,script=sha(Path(__file__)),reference=frozen['pixels'],pixels=digest(signed),
                  samples=int(signed.size),negative=int((signed<0).sum()),different=different,
                  worst_ulp=worst,outside_limit=rejected,transforms=frozen['transforms'])
    write(run/'verified.json',result)
    print(result['checks'],result['paired'],result['measured']['flux_bias'],flush=True)
    assert worst<=1 and all(result['checks'].values())


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('stage',choices=['predict','build','check'])
    for name in ('cli','case','lab','run'):
        arg.add_argument(name,type=Path)
    a = arg.parse_args()
    case = a.case.resolve()
    frozen = read(ROOT/'tracking/registered-color-m31.json')
    assert frozen==read(case/'measurement.json') and all(frozen['checks'].values())
    assert sha(ROOT/'tests/registered_color.py')==frozen['kernel']
    assert sha(ROOT/'tests/registered_color_field.py')==frozen['script']
    assert sha(case/'registration.csv')==frozen['transforms']
    if a.stage=='predict':
        predict(case,frozen)
    elif a.stage=='build':
        build(a.cli.resolve(),case,a.run.resolve(),frozen)
    else:
        check(a.cli.resolve(),case,a.lab.resolve(),a.run.resolve(),frozen)
