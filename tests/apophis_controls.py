"""Synthetic orientation, negative control, sky and quantization checks for the motion benchmark."""
import argparse
from pathlib import Path
import tempfile

import numpy as np
from astropy.io import fits

import apophis_bench as bench
from apophis_means import reference,ulps
from apophis_quality import aperture,flux,position_errors,profile
from motion_profiles import image
from standards import sha


def units():
    assert abs(aperture()[0].sum()-81*np.pi)<.3
    x=np.array([-1.,-.01,0.,.01,1.],dtype='f4')
    assert (ulps(x,np.nextafter(x,np.float32(-np.inf)))==1).all()
    assert ulps(np.float32(0.),np.float32(-0.))==0
    v,u=np.mgrid[:1024,:1024]
    rng=np.random.default_rng(954634)
    center=np.array([313.1,584.7])
    model=100*np.exp(-.5*((u-center[0])**2+(v-center[1])**2)/4)
    signal=2*np.pi*400
    assert abs(flux(model,center)/signal-1)<.001
    noise=rng.normal(0,1,size=model.shape)
    sky=model+noise-50.
    fit=profile(sky,center)
    assert fit['negative']>1000000 and fit['zeros']==0
    assert abs(fit['fwhm']/(2.35482*2)-1)<.025 and fit['center_error']<.1
    assert abs(fit['flux']/signal-1)<.03
    assert profile(np.zeros_like(model),center)['refused']=='no sky variance'
    mask,ring=aperture()
    expected=np.sqrt((mask**2).sum()+mask.sum()**2*np.pi/(2*ring.sum()))
    assert abs(fit['aperture_sigma']/expected-1)<.22
    pos=np.array([[0,0],[1,1],[2,2],[3,3]],dtype=float)
    assert position_errors(pos,pos)['passed']
    for delta in [np.array([[2,0]]*4),np.array([[0,0],[.8,0],[0,0],[0,0]])]:
        assert not position_errors(pos+delta,pos)['passed']
    a='log: Running command: psf\nx0=4.50px\ny0=2.50px\n'
    b='log: Running command: psf\nno target\n'
    assert bench.measure(a+b+a,10,3)==(None,[2])
    assert bench.measure(a+a,10,3)[0] is None
    missed=dict(repeatable=False)
    assert not any(bench.assessment(missed,True).values())
    invalid=dict(repeatable=True,score=dict(sampling=dict(over_one=0,lost_negative=1),
                 comparable=False,track=dict(passed=True),relative={'flux':.02,'fwhm':-.03}))
    gate=bench.assessment(invalid,True)
    assert not any(gate[k] for k in ('negative','scale','flux','width'))
    assert all(gate[k] for k in ('reference_samples','repeated','position'))
    print('Aperture, uncertainty, missing measurements, swap and signed rounding checks passed')


def calibration(root,exes):
    v,u=np.mgrid[:240,:320]
    files=[]
    pos=[]
    for i in range(5):
        x,y=64.3+i,55.6-i*.4
        pos.append([x,y])
        rng=np.random.default_rng(i+1105)
        z=.05+.5*np.exp(-.5*((u-x)**2+(v-y)**2)/2.3**2)+rng.normal(0,.001,u.shape)
        files.append(image(root/f'{i}.fit',60*i,z))
    pos=np.asarray(pos)
    hashes=[sha(p) for p in files]
    expected,_=reference(files,pos-pos[0])
    fixed,_=reference(files,np.zeros_like(pos))
    for app,exe in exes.items():
        for track in [False,True]:
            with tempfile.TemporaryDirectory(dir=root) as td:
                work=Path(td)
                paths=bench.scratch(work,files,hashes)
                option='--track-utc=1,-0.4,64,56' if track else None
                run=bench.reduce(work,paths,option,app,exe)
                assert run['produced'] and run['peak_rss']>0
                actual=fits.getdata(work/'average.fit')
                if not track:
                    np.testing.assert_array_max_ulp(fixed,actual,maxulp=1)
                else:
                    if app=='siril':
                        xy=np.array(run['psf'])
                        assert np.max(np.linalg.norm(xy-pos,axis=1))<.035
                        for i in range(1,6):
                            frame=fits.getdata(work/f'r_move_{i:05d}.fit')
                            center(frame,u,v,pos[0])
                    center(actual,u,v,pos[0])
                    rms=np.sqrt(np.mean((actual[45:67,54:76]-expected[45:67,54:76])**2))
                    assert rms<.002,rms
                assert [sha(p) for p in paths]==hashes
    assert [sha(p) for p in files]==hashes
    print('Known motion, header predictions, subpixel signs, and unregistered means passed')


def center(z,u,v,pos):
    active=np.maximum(z-.06,0.)
    xy=np.array([(active*u).sum(),(active*v).sum()])/active.sum()
    assert np.linalg.norm(xy-pos)<.05,(xy,pos)


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('siril',type=Path)
    a=arg.parse_args()
    units()
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        tools={'blood':a.cli.resolve(),'siril':a.siril.resolve()}
        print(bench.versions(tools,root))
        calibration(root,tools)


if __name__=='__main__':main()
