"""UTC moving-source estimator, deterministic detector coordinates and false matches."""
import argparse
import csv
from datetime import datetime,timedelta
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from astropy.io import fits
from scipy.ndimage import shift as resample

V,U=np.mgrid[:112,:128]
T0=datetime(2024,2,29,23,56,40)
OPTION='--track-utc=0.6,-0.3,64,56'


def image(path,t,z):
    h=fits.Header()
    h['TIMESYS']='UTC'
    h['EXPTIME']=11.
    h['DATE-OBS']=(T0+timedelta(seconds=t-5.5)).isoformat(timespec='milliseconds')
    fits.writeto(path,np.float32(z),h)
    return path


def spot(x,y,sigma,aspect=1.,angle=0.):
    dx=(U-x)*np.cos(angle)+(V-y)*np.sin(angle)
    dy=(V-y)*np.cos(angle)-(U-x)*np.sin(angle)
    return np.exp(-0.5*((dx/sigma)**2+(dy/(sigma*aspect))**2))


def make(folder,wide):
    key='broad' if wide else 'narrow'
    rng=np.random.default_rng(744103+int(wide))
    files=[]
    stars=[]
    for i in range(32):
        t=i*18.75+(141.125 if i>=11 else 0)
        x,y=np.array([64.18+.01*t,55.77-.005*t])+rng.normal(0,.63,2)
        sigma=rng.uniform(2.1,3.15) if wide else rng.uniform(.86,1.42)
        amp=rng.uniform(8,15) if wide else rng.uniform(24,38)
        sky=-35.+.033*U-.05*V
        z=sky+rng.normal(0,1,U.shape)+amp*spot(x,y,sigma,rng.uniform(.84,1.),rng.uniform(0,np.pi))
        files.append(image(folder/f'{key}{i:02}.fit',t,z))
        stars.append([x,y])
    return files,np.array(stars)


def score(cli,folder,wide):
    files,pos=make(folder,wide)
    key='broad' if wide else 'narrow'
    p=subprocess.run([cli,'registration',OPTION,*files],cwd=folder,capture_output=True,timeout=60)
    assert p.returncode==0,(key,p.stderr[:100])
    (folder/(key+'.csv')).write_bytes(p.stdout)
    rows=list(csv.DictReader(p.stdout.decode().splitlines()))
    assert len(rows)==len(files)
    def columns(x,y):return np.array([(float(r[x]),float(r[y])) for r in rows])
    xy=columns('measured_x_px','measured_y_px')
    shift=columns('dx_px','dy_px')
    np.testing.assert_allclose(xy-xy[0],shift,rtol=0,atol=2e-8)
    for name,v,gate in [('centroid',xy-pos,.25),('displacement',shift-(pos-pos[0]),.4)]:
        err=np.linalg.norm(v,axis=1)
        rms=np.sqrt(np.mean(err**2))
        print(key,name,'rms',round(rms,5),'max',round(max(err),5),flush=True)
        assert np.isfinite(err).all() and rms<=gate and max(err)<.75
    # Reconstruct the mean independently from the full-precision CSV offsets.
    # Include partial coverage at the edges and round one sample per light.
    master=folder/(key+'-mean.fit')
    subprocess.run([cli,'stack','mean',master,OPTION,*files],cwd=folder,timeout=30,check=True)
    total=np.zeros(U.shape)
    counts=np.zeros(U.shape,dtype=int)
    for path,(dx,dy) in zip(files,shift,strict=True):
        data=fits.getdata(path).astype(np.float32)
        sample=resample(data,(-dy,-dx),order=1,mode='constant',cval=np.nan,prefilter=False)
        valid=np.isfinite(sample)
        total[valid]+=sample[valid]
        counts+=valid
    assert counts.min()>=1 and counts.min()<len(files) and counts.max()==len(files)
    reference=(total/counts).astype('f4')
    actual=fits.getdata(master).astype('f4')
    print(key,'pixels',actual.size,'exact',np.sum(actual==reference),flush=True)
    np.testing.assert_array_max_ulp(actual,reference,maxulp=1)
    checkpoint=folder/(key+'.bmresume')
    for attempt in range(2):
        output=folder/f'{key}-resume{attempt}.fit'
        subprocess.run([cli,'resume','mean',checkpoint,output,OPTION,*files],cwd=folder,timeout=60,check=True)
        assert master.read_bytes()==output.read_bytes()
    return files


def negatives(cli,folder,files):
    rng=np.random.default_rng(125184)
    one=spot(64,56,1.1)
    spike=np.zeros(U.shape)
    spike[56,64]=2000
    line=spike.copy()
    line[56,60:69]=450
    gradient=20+.5*U-.1*V
    plateau=50*((abs(U-64)<=3)&(abs(V-56)<=3))
    cases={'empty':np.zeros(U.shape),'gradient':gradient,'hot':spike,'row':line,
           'hot_cluster':300*((abs(U-64.5)<=.5)&(abs(V-55.5)<=.5)),
           'flat_3':np.minimum(22*spot(64,56,2.3),18),
           'flat_2':np.minimum(22*spot(64.5,56.5,1.3),18),
           'flat_4':np.minimum(22*spot(64.5,56.5,2.4),16),
           'near_broad':50*(spot(61.25,56,2.3)+spot(66.75,56,2.3)),
           'negative':-50*one,'saturated':plateau,'pair':50*(one+spot(68,56,1.1)),
           'diagonal':50*(one+.85*spot(59,51,1.4)),
           'blend':50*(one+.9*spot(67,56,1.1)),'outside':50*spot(78,56,1.3),
           'streak':90*spot(64,56,4.8,.18,.44),
           'weak':1.4*spot(64,56,2.4)+rng.normal(0,1,U.shape),
           'two_broad':10*(spot(60,56,2.3)+spot(68,56,2.3))+rng.normal(0,1,U.shape)}
    cases['near_noisy']=12*(spot(61.25,56,2.3)+spot(66.75,56,2.3))+np.random.default_rng(11660).normal(0,1,U.shape)
    for k in range(16):cases['noise'+str(k)]=gradient+rng.normal(0,1,U.shape)
    errors=[]
    for key,pixels in cases.items():
        bad=image(folder/(key+'.fit'),21,pixels)
        p=subprocess.run([cli,'registration',OPTION,files[0],bad],cwd=folder,capture_output=True,timeout=30)
        if p.returncode!=1 or p.stdout or b'Light 2' not in p.stderr or b'target' not in p.stderr.lower():
            errors.append(key)
    print('rejections',len(cases)-len(errors),'of',len(cases),errors,flush=True)
    assert not errors


def gradients(cli,folder,first):
    rng=np.random.default_rng(11660)
    # Independent Gaussian noise with two slopes and negative backgrounds.
    errors=[]
    for i in range(32):
        u,v=(.6,-.25) if i<16 else (2.,-.9)
        z=-86+u*U+v*V+18*spot(64.32,55.66,2.6)+rng.normal(0,1,U.shape)
        path=image(folder/f'slope{i}.fit',21,z)
        out=subprocess.check_output([cli,'registration',OPTION,first,path],cwd=folder,timeout=10)
        r=list(csv.DictReader(out.decode().splitlines()))[1]
        errors.append([float(r['measured_x_px'])-64.32,float(r['measured_y_px'])-55.66])
    for part in [errors[:16],errors[16:]]:
        bias=np.linalg.norm(np.mean(part,axis=0))
        rms=np.sqrt(np.mean(np.sum(np.square(part),axis=1)))
        print('gradient bias',round(bias,5),'rms',round(rms,5))
        assert bias<.15 and rms<.25


def previous_checkpoints(prior,cli,folder):
    # Check compatibility on identical files with a pre-windowing build.
    # An old UTC refinement manifest must never authorize the new kernel.
    files=sorted(folder.glob('narrow[0-9][0-9].fit'))
    assert len(files)==32
    for key,flag,compatible in [('timed',OPTION,False),('fixed','--track-utc=0.6,-0.3',True),
                                  ('ordinal','--track=0.22,-0.11,64,56',True)]:
        ck=folder/(key+'-old.bmresume')
        a=folder/(key+'-old.fit')
        b=folder/(key+'-retry.fit')
        def run(binary,path):
            return subprocess.run([binary,'resume','mean',ck,path,flag,*files],cwd=folder,
                                  timeout=60,capture_output=True)
        old=run(prior,a)
        assert old.returncode==0,(key,old.stderr[:120])
        saved=ck.read_bytes()
        new=run(cli,b)
        assert ck.read_bytes()==saved
        if compatible:
            assert new.returncode==0 and a.read_bytes()==b.read_bytes()
            # Fresh computation must agree as well as a restored output.
            fresh=folder/(key+'-fresh.fit')
            subprocess.run([cli,'stack','mean',fresh,flag,*files],cwd=folder,check=True,timeout=60)
            assert a.read_bytes()==fresh.read_bytes()
        else:assert new.returncode==1 and not b.exists()
        print('previous checkpoint',key,'matched' if compatible else 'refused safely',flush=True)


def trial(cli,folder,prior):
    first=score(cli,folder,False)
    gradients(cli,folder,first[0])
    negatives(cli,folder,first)
    score(cli,folder,True)
    if prior:previous_checkpoints(prior.resolve(),cli,folder)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('--keep',type=Path)
    arg.add_argument('--prior',type=Path)
    a=arg.parse_args()
    if a.keep:
        a.keep.mkdir()
        trial(a.cli.resolve(),a.keep.resolve(),a.prior)
    else:
        with tempfile.TemporaryDirectory() as work:trial(a.cli.resolve(),Path(work),a.prior)
