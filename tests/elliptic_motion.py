"""Motion accuracy with noncircular seeing, spatial slopes and isolated wing defects."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from motion_profiles import U,V,image,OPTION
from apophis_quality import position_errors


def series(folder,key,beta=None):
    rng=np.random.default_rng(539801+int(beta or 0))
    paths=[]
    actual=[]
    for i in range(64):
        t=i*11.531+(92.125 if i>=32 else 0)
        x,y=np.array([64.18+.01*t,55.77-.005*t])+rng.normal(0,.58,2)
        major=rng.uniform(1.7,2.95)
        minor=major*rng.uniform(.72,.93)
        a=rng.uniform(0,np.pi)
        amplitude=rng.uniform(15,35)
        u,v=(U-x),(V-y)
        r2=((u*np.cos(a)+v*np.sin(a))/major)**2+((v*np.cos(a)-u*np.sin(a))/minor)**2
        shape=(1+r2*(2**(1/beta)-1)/(2*np.log(2)))**(-beta) if beta else np.exp(-.5*r2)
        data=-54+rng.uniform(-.7,.7)*u+rng.uniform(-.7,.7)*v+amplitude*shape+rng.normal(0,1,U.shape)
        if i%2==0:
            # One positive noise outlier in a different quadrant each time.
            phase=(i//2)*np.pi/2+.24
            data[round(y+3*np.sin(phase)),round(x+3*np.cos(phase))]+=10
        paths.append(image(folder/f'{key}{i:02}.fit',t,data))
        actual.append([x,y])
    return paths,np.array(actual)


def development(folder):
    record=json.loads((folder/'motion.json').read_bytes())
    for name,bound in [('kb88-full',.10),('kb88-gap',.11)]:
        trial=record['trials'][name]
        method=trial['methods']['utc_refined']
        assert not trial['reference_issues'] and method['passed']
        assert method['displacement']['rms']<=bound
        assert np.max(np.abs(method['mean_error']))<=.05
        assert method['displacement']['n']==len(trial['ids'])-2
        print(name,'displacement RMS',method['displacement']['rms'],'XY bias',method['mean_error'])


def run(cli,folder):
    failed=[]
    for key,beta in [('elliptic',None),('wings',3.5)]:
        paths,pos=series(folder,key,beta)
        p=subprocess.run([cli,'registration',OPTION,*paths],cwd=folder,capture_output=True,timeout=60)
        if p.returncode:
            print(key,'refused',p.stderr[:120])
            failed.append(key)
            continue
        rows=list(csv.DictReader(p.stdout.decode('ascii').splitlines()))
        assert len(rows)==len(paths)
        xy=np.array([[float(r[k]) for k in ('measured_x_px','measured_y_px')] for r in rows])
        score=position_errors(xy,pos)
        err=np.linalg.norm(xy-pos,axis=1)
        bias=float(np.linalg.norm((xy-pos).mean(axis=0)))
        centroid=float(np.mean(err**2)**.5)
        shift=score['displacement']['rms']
        print(key,'centroid RMS',round(centroid,6),'max',round(err.max(),6),
              'bias',round(bias,6),'displacement',round(shift,6),flush=True)
        (folder/f'{key}.csv').write_bytes(p.stdout)
        subprocess.run([cli,'stack','mean',folder/f'{key}-mean.fit',OPTION,*paths],cwd=folder,check=True)
        if not (centroid<=.09 and err.max()<=.24 and bias<=.025 and shift<=.15 and score['passed']):
            failed.append(key)
    assert not failed,failed


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('--keep',type=Path)
    arg.add_argument('--development',type=Path,help='Require both kb88 development goals')
    a=arg.parse_args()
    if a.development:development(a.development)
    if a.keep:
        a.keep.mkdir()
        run(a.cli.resolve(),a.keep.resolve())
    else:
        with tempfile.TemporaryDirectory() as td:run(a.cli.resolve(),Path(td))
