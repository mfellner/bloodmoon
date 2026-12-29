"""UTC motion in detector pixels per minute. Synthetic inputs, no network."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from astropy.io import fits


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def generate(root):
    t0=datetime(2024,2,29,23,59,40,tzinfo=timezone.utc)
    y,x=np.mgrid[:112,:128]
    paths=[]
    for i,(delta,seconds) in enumerate([(0,5.75),(20,11),(90,4.5),(150,2)]):
        start=t0+timedelta(seconds=delta-seconds/2)
        assert start+timedelta(seconds=seconds/2)==t0+timedelta(seconds=delta)
        r2=(x-35-delta/5)**2+(y-70+delta/10)**2
        image=(-4.5+128*np.exp(-r2/3.125)).astype('f4')
        h=fits.Header()
        h['OBJECT']='Moving source'
        if i==1:
            h['DATE-OBS']=start.date().isoformat()
            h['TIME-OBS']=start.time().isoformat(timespec='milliseconds')
        else:
            h['DATE-OBS']=start.replace(tzinfo=None).isoformat(timespec='milliseconds')+('Z' if i==2 else '')
        if i!=2:h['TIMESYS']='UTC'
        h['EXPOSURE' if i==1 else 'EXPTIME']=float(seconds)
        if i==2:h['EXPOSURE']=float(seconds)
        path=root/f'light{i}.fit'
        fits.writeto(path,image,h)
        paths.append(path)
    return paths


def trial(cli,root):
    def invoke(*args,code=0):
        p=subprocess.run([cli,*args],cwd=root,capture_output=True,timeout=60)
        assert p.returncode==code,(args[:4],p.returncode,p.stderr[:175])
        return p.stderr.decode()
    def result(name,flag,inputs,mode='mean'):
        out=root/(name+'.fit')
        invoke('stack',mode,out,flag,*inputs)
        return out
    # A registered RGB image keeps the reference row order only. The
    # first file here is a dark with the opposite FITS Bayer convention.
    common = np.arange(72, dtype='f4').reshape(8, 9)-12.5
    source = fits.Header({'BAYERPAT': 'GBRG', 'ROWORDER': 'TOP-DOWN', 'EXPTIME': 300})
    calibration = fits.Header({'BAYERPAT': 'RGGB', 'ROWORDER': 'BOTTOM-UP'})
    fits.writeto(root/'grid.fit', common, source)
    fits.writeto(root/'pedestal.fit', np.zeros_like(common), calibration)
    invoke('calibrate', 'DLL', 'mean', 'grid-out.fit', '--track=0,0',
           'pedestal.fit', 'grid.fit', 'grid.fit')
    rgb, hdr = fits.getdata(root/'grid-out.fit', header=True)
    assert hdr['ROWORDER'] == 'TOP-DOWN' and hdr.count('ROWORDER') == 1
    assert 'EXPTIME' not in hdr and 'BAYERPAT' not in hdr
    assert rgb.shape == (3, 8, 9)
    for row, col, channel in ((0, 0, 1), (0, 1, 2), (1, 0, 0), (1, 1, 1)):
        np.testing.assert_array_equal(rgb[channel, row::2, col::2], common[row::2, col::2])
    paths=generate(root)
    originals=[digest(p) for p in paths]
    a=fits.getdata(paths[0])
    old=result('ordinal','--track=10,-5',paths)
    assert digest(old)=='4e1e4a1bd89b0af36da8985ae3ce768526b46ee172b38ca99efc5cd8f3490cf1'
    before=fits.getdata(old)
    assert before[70,35]<0.65*a[70,35]
    print('Ordinal',float(before[70,35]),'expected',float(a[70,35]),'SHA-256',digest(old),flush=True)
    opt='--track-utc=12,-6'
    direct=result('timed',opt,paths)
    def aligned(out):
        image,h=fits.getdata(out,header=True)
        assert image.shape==a.shape and np.isfinite(image).all()
        assert 'CTYPE1' not in h
        np.testing.assert_array_equal(image[22:101,18:80],a[22:101,18:80])
        assert image.max()==123.5 and image.min()==-4.5
    aligned(direct)
    for label,flag,files,mode in [
        ('follow',opt+',35,70',paths,'mean'),('missed',opt,[paths[0],*paths[2:]],'mean'),
        ('median',opt,paths,'median'),('refine',opt+',35,70',paths,'median')]:
        aligned(result(label,flag,files,mode))
    # A calibration exposure is not part of the track and needs no clock.
    bias=root/'bias.fit'
    fits.writeto(bias,np.full_like(a,3.0))
    invoke('calibrate','LBLLL','mean','calibrated.fit',opt,paths[0],bias,*paths[1:])
    np.testing.assert_array_equal(fits.getdata(root/'calibrated.fit'),fits.getdata(direct)-3.0)
    # A report must describe the offsets actually used by stacking.
    def report(flag,files,roles=(),status=0):
        p=subprocess.run([cli,'registration',flag,*roles,*files],cwd=root,capture_output=True,timeout=60)
        assert p.returncode==status,(flag,p.returncode,p.stderr[:175])
        if status:
            assert p.stdout==b'',p.stdout[:80]
            return p.stderr.decode()
        return p.stdout
    def verify(data,follow,timed):
        rows=list(csv.DictReader(data.decode().splitlines()))
        assert len(rows)==4
        for i,row in enumerate(rows):
            assert row['light']==str(i+1)
            assert row['unit']==('utc_minute' if timed else 'light')
            assert row['status']==('reference' if i==0 else 'refined' if follow else 'constant')
            step=[0,20/60,1.5,2.5][i] if timed else i
            assert float(row['step'])==step
            predicted=step*np.array([12,-6] if timed else [10,-5])
            actual=np.array([0,4,18,30])[i]*np.array([1,-.5])
            offset=lambda a,b:np.array([float(row[a]),float(row[b])])
            np.testing.assert_allclose(offset('dx_px','dy_px'),actual if follow else predicted,rtol=0,atol=1.e-6)
            for key,delta in [('predicted',predicted),('measured',actual)]:
                x,y=key+'_x_px',key+'_y_px'
                if follow:np.testing.assert_allclose(offset(x,y),[35,70]+delta,rtol=0,atol=1.e-6)
                else:assert row[x]==row[y]==''
    for title,flag in [('ordinal','--track=10,-5'),('timed',opt)]:
        for refine in [False,True]:
            settings=flag+(',35,70' if refine else '')
            raw=report(settings,paths)
            verify(raw,refine,title=='timed')
            corrected=report(settings,[bias,*paths],['--roles=BLLLL'])
            verify(corrected,refine,title=='timed')
            (root/(title+('-follow' if refine else '')+'.csv')).write_bytes(raw)
            (root/(title+('-follow' if refine else '')+'-cal.csv')).write_bytes(corrected)
    print('All four motion modes reported predicted and measured offsets, raw and calibrated')
    # A report must describe even shifts too small for nine fixed decimals.
    rate=np.array([1.e-12,-0.31984204067751243],dtype=float)
    flag='--track='+','.join(map(str,rate))
    micro=report(flag,paths)
    for i,r in enumerate(csv.DictReader(micro.decode().splitlines())):
        np.testing.assert_array_equal([float(r['dx_px']),float(r['dy_px'])],i*rate)
    assert report(flag,[bias,*paths],['--roles=BLLLL'])==micro
    (root/'precise.csv').write_bytes(micro)
    print('Exact non-integral motion numbers, raw and calibrated')
    # A completed checkpoint cannot be reused with changed units or input bytes.
    ck=root/'clock.bmresume'
    invoke('resume','mean',ck,'resume.fit',opt,*paths)
    assert digest(root/'resume.fit')==digest(direct)
    fingerprint=digest(ck)
    invoke('resume','mean',ck,'bad.fit','--track=12,-6',*paths,code=1)
    assert not (root/'bad.fit').exists() and digest(ck)==fingerprint
    print('UTC midnight, omitted light, unequal durations, centroid, median and restart matched')
    fixture=fits.getheader(paths[2])
    def refuse(label,changes,duplicate=None,slot=2,flag=opt):
        h=fixture.copy()
        for k,v in changes.items():
            if v is None:del h[k]
            else:h[k]=v
        if duplicate:h.append((duplicate,h[duplicate]))
        file=root/(label+'.fit')
        fits.writeto(file,fits.getdata(paths[2]),h)
        bad=paths.copy()
        bad[slot]=file
        msg=invoke('stack','mean','bad.fit',flag,*bad,code=1)
        assert 'UTC' in msg and f'Light {slot+1}' in msg,(label,msg[:150])
        assert not (root/'bad.fit').exists()
    for i,(key,value) in enumerate([('TIMESYS','TAI'),('TIMEUNIT','d'),('TIME-OBS','00:01:07.751'),
                      ('EXPTIME',3.5),('DATE-OBS',None),('DATE-OBS','2024-02-30T00:01:07'),
                      ('DATE-OBS','2024-03-01'),('DATE-OBS','2024-03-01T00:01:07+02:00'),
                      ('DATE-OBS','2024-02-29T23:59:57.750'),
                      ('DATE-OBS','2024-02-29T23:59:57.749')]):
        refuse(f'bad{i}',{key:value})
    refuse('missing',{'EXPTIME':None,'EXPOSURE':None},slot=0)
    refuse('zero',{'EXPTIME':0,'EXPOSURE':0})
    for key in ['EXPTIME','EXPOSURE','DATE-OBS','TIMESYS','TIMEUNIT','TIME-OBS']:
        default={'TIMEUNIT':'s','TIMESYS':'UTC','TIME-OBS':'00:01:07.750'}
        refuse('double-'+key,{key:default[key]} if key in default else {},duplicate=key)
    # A missing source in a valid sequence is different from a missing clock.
    lost=root/'lost.fit'
    fits.writeto(lost,np.zeros_like(a),fixture)
    invoke('stack','mean','bad.fit',opt+',35,70',*paths[:2],lost,paths[3],code=1)
    assert not (root/'bad.fit').exists()
    assert 'Light 3' in report(opt+',35,70',paths[:2]+[lost,paths[3]],status=1)
    assert 'Light 3' in report(opt,paths[:2]+[root/'bad0.fit',paths[3]],status=1)
    assert digest(ck)==fingerprint
    invoke('resume','mean',ck,'bad.fit',opt,*paths[:2],lost,paths[3],code=1)
    assert not (root/'bad.fit').exists() and digest(ck)==fingerprint
    invoke('resume','mean',ck,'retry.fit',opt,*paths)
    assert digest(root/'retry.fit')==digest(direct)
    invoke('stack','mean',direct,opt,*paths,code=1)
    assert digest(direct)==digest(root/'retry.fit')
    assert [digest(p) for p in paths]==originals
    print('All invalid clocks, lost target, collision and stale replay refused. Retry preserved original files.')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('--keep',type=Path)
    a=arg.parse_args()
    if a.keep:
        a.keep.mkdir()
        trial(a.cli.resolve(),a.keep)
    else:
        with tempfile.TemporaryDirectory() as work:trial(a.cli.resolve(),Path(work))
