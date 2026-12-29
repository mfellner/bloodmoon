"""Independent pairwise accumulation, each undirected edge visited once."""
import argparse
import json
from pathlib import Path
import tempfile

import numpy as np
from astropy.io import fits

from tarantula import sha, write, selection
from tarantula_noise import sampled
from tarantula_signal import background, differential
from apophis_means import ulps


def diffuse(z,amount):
    sigma,_ = sampled(z)
    f = z.astype('f8')
    correction = np.zeros_like(f)
    if not sigma or not amount:
        return z.copy()
    # Pixel differences of independent equally noisy samples have
    # standard deviation sqrt(2)*sigma. Tukey biweight, 3-sigma cutoff.
    for scale in (1,2):
        for v,u in ((0,1),(1,0),(1,1),(1,-1)):
            dx,dy = u*scale,v*scale
            right = np.s_[dy:,max(0,dx):f.shape[1]+min(dx,0)]
            left = np.s_[:f.shape[0]-dy,max(0,-dx):f.shape[1]-max(0,dx)]
            delta = f[right]-f[left]
            w = np.square(np.maximum(0.,1.-np.square(delta)/(18.*sigma*sigma)))
            flow = delta*w*(amount/7.5)/(dx*dx+dy*dy)
            correction[left] += flow
            correction[right] -= flow
    return (f+correction).astype('f4')


def planted(cli=None):
    rng = np.random.default_rng(152109)
    z = rng.normal(10.,1.,(512,512)).astype('f4')
    z[2,2] = -1.
    err = np.ones_like(z,dtype='f8')
    dq = np.zeros_like(z,dtype='i8')
    dq[32,32] = 1
    y,x = np.mgrid[-9:10,-9:10]
    for i in range(8):
        for j in range(8):
            z[i*64+3:i*64+22,j*64+3:j*64+22] += 250*np.exp(-.5*((x+.1)**2+(y-.2)**2)/(1.2+.04*j)**2)
    if cli:
        from tarantula_detail import evaluate
        with tempfile.TemporaryDirectory() as work:
            r = evaluate(cli,Path(work)/'planted',z,err,dq)
            json.dumps(r,allow_nan=False)
            assert all(r['checks'].values()) and r['psf']['worst']<.01 and r['paired']['all']['n']==64
            for kind in ('original','added'):
                root = Path(work)/'planted'/kind
                reference = diffuse(fits.getdata(root/'input.fit').astype('f4'),.5)
                assert ulps(fits.getdata(root/'denoise.fit'),reference).max()<=1
    return z,err,dq


def screen(cache,case,record):
    old = json.loads((case/'report.json').read_bytes())
    assert old['split']=='development'
    results = []
    for plan,row in zip(selection('development'),old['images'],strict=True):
        assert plan['id']==row['id']
        source = cache/(row['id']+'_flt.fits')
        with fits.open(source) as hd:
            err,dq = hd['ERR'].data.astype('f8'),hd['DQ'].data.astype('i8')
        data = []
        for kind in ('original','added'):
            root = case/row['id']/kind
            layers = {}
            for name in ('input','stars','starless','starmask','range'):
                path = root/(name+'.fit')
                assert sha(path)==row[kind]['sha256'][name]
                layers[name] = fits.getdata(path).astype('f4')
            layers['denoise'] = diffuse(layers['input'],.5)
            data.append(layers)
        paired = differential(*data,row['paired']['positions'])['all']
        sky = background(data[0],err,dq)['low']['all']
        stats = dict(id=row['id'],flux=paired['linear_bias'],width=paired['width_ratio'],
                     missing=paired['missing_width'],low=sky)
        print(row['id'],stats['flux']['estimate'],stats['width']['estimate'],sky['denoise']/sky['input'])
        results.append(stats)
    write(record,results)
    assert all(abs(r['flux']['estimate'])<=.01 and not r['missing'] and
               abs(r['width']['estimate']-1.)<=.02 and r['low']['denoise']<r['low']['input'] for r in results)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--cli',type=Path)
    arg.add_argument('--screen',nargs=3,type=Path,metavar=('CACHE','DATA','RECEIPT'))
    a=arg.parse_args()
    if a.cli:
        planted(a.cli.resolve())
    if a.screen:
        screen(*a.screen)
    assert a.cli or a.screen
