"""Separate geometric sampling from CFA recovery on the frozen synthetic grid."""
import argparse
from pathlib import Path

import numpy as np
from astropy.io import fits
from scipy import ndimage
from scipy.special import ndtr

from dslr import sha
from dslr_night import SETTINGS, siril_cmd, timed
import dslr_quality as quality
from dslr_registration import color
from flip_siril import write
from passband import weights

SHIFTS = [(i/4,j/4) for j in range(4) for i in range(4)]
BANDS = quality.BANDS


def planes(z):
    return np.array([color(z,'GBRG',b) for b in BANDS])


def catalogue():
    rng = np.random.default_rng(129151)
    pts = np.array([(x,y) for y in range(32,768,64) for x in range(32,768,64)])
    points = pts+rng.uniform(-4,4,pts.shape)
    widths = np.resize([2.,2.4,2.8],len(points))
    sigma = widths/(2*np.sqrt(2*np.log(2)))
    gain = rng.uniform(.65,1.35,(len(points),3))
    gain[:,1] = 1.
    signals = np.exp(rng.uniform(np.log(4000),np.log(24000),len(points)))
    blank = np.array([(x,y) for y in range(64,768,64) for x in range(64,768,64)])
    sites = np.tile(quality.CFA,(384,384))
    frames = []
    for dx,dy in SHIFTS:
        frame = np.full((768,768),180.)
        for k, (x,y) in enumerate(points+[dx,dy]):
            i, j = round(x), round(y)
            sy, sx = slice(j-10,j+11), slice(i-10,i+11)
            def psf(t):
                return np.diff(ndtr((np.arange(-10,12)-.5-t)/sigma[k]))
            wave = psf(y-j)[:,None]*psf(x-i)
            frame[sy,sx] += signals[k]*gain[k,sites[sy,sx]]*wave
        raw = np.rint(rng.poisson(frame)+rng.normal(0.,5.,frame.shape))
        assert raw.min() > 0 and raw.max() < 30000
        frames.append(raw.astype('f4'))
    truth = np.mean([[quality.flux(z,p,raw=True) for p in points+shift]
                     for z,shift in zip(frames,SHIFTS,strict=True)],axis=0)
    return frames, points, blank, truth


def siril_colors(frames, exe, root):
    root.mkdir()
    h = fits.Header({'BAYERPAT':'GBRG','ROWORDER':'TOP-DOWN','EXPTIME':300.})
    dark = np.full(frames[0].shape,500,dtype='u2')
    fits.writeto(root/'dark.fit',dark,h)
    for i, z in enumerate(frames,1):
        fits.writeto(root/f'light_{i:05}.fit',z.astype('u2')+dark,h)
    cmd = siril_cmd(exe,root,SETTINGS+['calibrate light_ -dark=dark.fit -cfa -debayer'])
    timed(root/'siril.log',root,cmd)
    results = []
    sites = np.tile(quality.CFA,(384,384))
    for i,z in enumerate(frames,1):
        data, header = fits.getdata(root/f'pp_light_{i:05}.fit',header=True)
        assert header['BITPIX']==-32 and data.shape==(3,768,768)
        assert header['ROWORDER'] in ('BOTTOM-UP','TOP-DOWN')
        if header['ROWORDER']=='BOTTOM-UP':
            data = data[:,::-1]
        rgb = (data.astype('f8')*65535).astype('f4')
        for c in range(3):
            values = np.abs(rgb[c]-z)[sites==c]
            if i==1:
                print('Detector check',i,c,np.median(values),values.max())
            assert np.median(values) < .01
        results.append(rgb)
    return results


def register(rgb,delta,filtered):
    if not any(delta):
        return rgb
    if not filtered:
        return ndimage.shift(rgb,(0,-delta[1],-delta[0]),order=1,prefilter=False,
                             mode='constant',cval=np.nan)
    tmp = rgb.astype('f8')
    for axis, offset in [(-1,delta[0]),(-2,delta[1])]:
        tmp = ndimage.correlate1d(tmp,weights(offset)[0],axis=axis,origin=-1,mode='nearest')
        if offset:
            edge = [slice(None)]*3
            edge[axis] = -1
            tmp[tuple(edge)] = np.nan
    return tmp.astype('f4')


def recover(z):
    out = planes(z)
    # The eight weights are centered half-way between samples 3 and 4.
    # Rotate the integer grid for green. For the other two colors the
    # missing point may require a half-step horizontally, vertically or both.
    y,x = np.indices(z.shape)
    t = np.arange(-7,8,2)
    mid = weights(.5)[0]
    green = np.zeros((15,15))
    green[7+(t[:,None]-t)//2,7+(t[:,None]+t)//2] = mid[:,None]*mid
    site = quality.CFA[y%2,x%2]
    vertical = np.zeros((15,1))
    vertical[t+7,0] = mid
    for c in range(3):
        kernels = [(site!=1,green)]
        if c!=1:
            same_row = quality.CFA[y%2,(x+1)%2]==c
            same_col = quality.CFA[(y+1)%2,x%2]==c
            kernels = [(same_row,vertical.T),(same_col,vertical),
                       ((site!=c)&(site!=1),vertical@vertical.T)]
        for use,kernel in kernels:
            dy, dx = np.array(kernel.shape)//2
            use &= (y>=dy)&(x>=dx)&(y<z.shape[0]-dy)&(x<z.shape[1]-dx)
            proposal = ndimage.correlate(z,kernel,output='f8')
            out[c,use] = proposal[use].astype('f4')
        np.testing.assert_array_equal(out[c,site==c],z[site==c])
    return out


def controls():
    y,x = np.indices((48,52))
    mask = quality.CFA[y%2,x%2]
    for c in range(3):
        z = np.zeros((48,52),dtype='f4')
        j,i = np.argwhere(mask[18:20,20:22]==c)[0]+[18,20]
        z[j,i] = -314.
        rgb = recover(z)
        assert rgb[c,j,i]==-314. and (np.delete(rgb,c,axis=0)==0).all()
        assert abs(rgb[c].sum(dtype=float)+(2 if c==1 else 4)*314.) < .001
    flat = np.array([-100.,1.,65000.])[:,None,None]
    for signal in [flat+np.zeros_like(x),flat+x+3*y]:
        rgb = recover(np.choose(mask,signal).astype('f4'))
        np.testing.assert_allclose(rgb[:,7:-7,7:-7],signal[:,7:-7,7:-7],rtol=0,atol=1.e-6)
        for filtered in (False,True):
            shifted = register(rgb,(.25,.75),filtered)
            slope = 2.5 if signal[0,0,1]!=signal[0,0,0] else 0
            np.testing.assert_allclose(shifted[:,12:-12,12:-12],
                                       signal[:,12:-12,12:-12]+slope,rtol=0,atol=1.e-5)


def evaluate(rgb,points,blank,truth,filtered):
    total = np.zeros_like(rgb[0],dtype='f8')
    count = np.zeros_like(rgb[0],dtype='u2')
    for z,shift in zip(rgb,SHIFTS,strict=True):
        image = register(z,shift,filtered)
        valid = np.isfinite(image)
        np.add(total,image,where=valid,out=total)
        count += valid
    assert count.min()>=1 and count[:,16:-16,16:-16].min()==len(SHIFTS)
    metrics,stars,widths,sky = quality.evaluate((total/count).astype('f4'),points,blank,truth)
    return metrics,np.column_stack((stars[:,1],widths)),sky


def compare(test,control):
    metrics, samples, skies = test
    b = quality.ratios(samples,control[1],skies,control[2])
    checks = dict(flux=all(abs(v)<=.01 for v in metrics['flux_bias'].values()),
                  band=all(v['rms']<=.05 for v in metrics['magnitude'].values()),
                  color=all(metrics[k]['rms']<=.05 for k in ('blue_green','red_green')),
                  width=abs(b['width'][0]-1.)<=.02, snr=b['snr'][2]>=1.)
    return dict(measured=metrics,paired=b,checks=checks)


def screen(exe,root):
    controls()
    frames,points,blank,truth = catalogue()
    ref = evaluate(siril_colors(frames,exe,root),points,blank,truth,False)
    results = dict(siril=sha(exe),script=sha(Path(__file__)),reference=ref[0],tests={})
    old = [planes(z) for z in frames]
    for key in ('baseline','geometry','sensor'):
        candidate = [recover(z) for z in frames] if key=='sensor' else old
        test = evaluate(candidate,points,blank,truth,key=='geometry')
        row = compare(test,ref)
        results['tests'][key] = row
        print(key,row['checks'],row['paired'],row['measured']['flux_bias'],flush=True)
        if all(row['checks'].values()):
            break
    write(root/'screen.json',results)
    assert all(row['checks'].values()), 'No qualifying sampler'


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('siril',type=Path)
    arg.add_argument('root',type=Path)
    a = arg.parse_args()
    screen(a.siril.resolve(),a.root.resolve())
