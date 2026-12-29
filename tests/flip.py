"""Independent orientation and held-out astrometry for the Holomon field.

Match images at half resolution, allowing a half turn. Pick faint stars
without consulting the fitted transform. Guide positions are used only
to exclude measurements. No image bytes leave the supplied directories.
"""
from pathlib import Path
import argparse
import csv
import io
import subprocess
import time
import tempfile

from astropy.io import fits
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.optimize import least_squares
from scipy.signal import fftconvolve
from scipy.spatial import cKDTree

from registered_nights import sources


def guides(cli, file):
    data=subprocess.run([cli,'stars',file,'--guides'],capture_output=True,check=True,timeout=60)
    rows=list(csv.DictReader(io.StringIO(data.stdout.decode())))
    return np.array([[float(r['x']),float(r['y'])] for r in rows]).reshape(-1,2)


def highpass(a):
    # Orient the detector first, then drop unpaired high-edge pixels.
    h,w=(n//2 for n in a.shape)
    b=a[:2*h,:2*w].reshape(h,2,w,2).mean(axis=(1,3))
    level=np.median(b)
    mad=np.median(abs(b-level))
    cut=np.clip(b-level,-6*mad,60*mad)
    band=gaussian_filter(cut,1.3)-gaussian_filter(cut,10)
    norm=np.linalg.norm(band)
    return band/norm if norm>0 else np.zeros_like(band)


def match(b,a):
    c=fftconvolve(b,a[::-1,::-1],mode='same')
    iy,ix=np.unravel_index(c.argmax(),c.shape)
    return float(c[iy,ix]),2*np.array([ix-c.shape[1]//2,iy-c.shape[0]//2])


Y,X=np.indices((21,21))-10
edge=X*X+Y*Y>=80


def measure(a, x, y):
    x,y=int(x),int(y)
    if x<12 or x>=a.shape[1]-12 or y<12 or y>=a.shape[0]-12:
        return None
    patch=a[y-10:y+11,x-10:x+11].astype('f8')
    sky=np.median(patch[edge])
    noise=max(1.,1.4826*np.median(np.abs(patch[edge]-sky)))
    top=np.percentile(patch[8:13,8:13],80)-sky
    if top<12*noise or patch.max()>62000:
        return None

    def residual(p):
        floor,amp,dx,dy,width=p
        r=(X-dx)**2+(Y-dy)**2
        return (floor+amp*np.exp(-0.5*r/(width**2))-patch).ravel()

    result=least_squares(residual,[sky,top,0.,0.,3.],loss='soft_l1',f_scale=2*noise,
                         max_nfev=35,xtol=1e-6,ftol=1e-6)
    _,amp,dx,dy,width=result.x
    if (not result.success or amp<12*noise or abs(dx)>3 or abs(dy)>3
        or not 1.0<width<7.5 or np.median(abs(result.fun))>0.15*amp):
        return None
    return np.array([x+dx,y+dy])


def detections(image, omitted):
    band=gaussian_filter(image,2)-gaussian_filter(image,9)
    mad=np.median(abs(band-np.median(band)))
    peaks=(maximum_filter(band,13)==band)&(band>12*mad)
    y,x=np.nonzero(peaks)
    coords=np.stack((x,y),axis=1)
    return coords[cKDTree(omitted).query(coords)[0]>18]


def masked(cli,path,points,dest):
    # Work in the original detector grid. Overwrite only the in-memory copy.
    # Masked stars cannot contribute their profiles to the alignment fit.
    image=fits.getdata(path).copy()
    for x,y in points:
        x,y=round(x),round(y)
        area=image[max(0,y-16):y+17,max(0,x-16):x+17]
        area[:]=np.median(area)
    fits.writeto(dest,image)
    g=guides(cli,dest)
    if len(points):
        assert cKDTree(g).query(points)[0].min()>15


def omitted(args,path):
    return np.empty((0,2)) if args.mask else guides(args.cli,path)


def experiment(args,work):
    groups=sources('holomon',args.raw)
    def master(key):
        return np.median([fits.getdata(f).astype('f4') for f in groups[key]],axis=0)
    dark=master('D')
    flat=master('F')-master('B')
    scale=(flat.astype('f8')/flat.mean(dtype='f8')).astype('f4')
    paths=groups['L']
    assert len(paths)==353 and paths[0].stem=='hatp16b-098' and paths[177].stem=='hatp16b-275'
    args.out.mkdir(exist_ok=False)
    for mode in ('shift','similarity'):
        data=subprocess.run([args.cli,'registration',mode,*paths],check=True,capture_output=True,timeout=360)
        (args.out/(mode+'.csv')).write_bytes(data.stdout)
    rows=list(csv.DictReader(open(args.out/'similarity.csv')))
    shifts=list(csv.DictReader(open(args.out/'shift.csv')))
    assert len(rows)==len(shifts)==353

    def read(path):
        return (fits.getdata(path).astype('f4')-dark)/scale

    start=time.monotonic()
    ref=read(paths[0])
    fixed=highpass(ref)
    anchors=detections(ref,omitted(args,paths[0]))
    tree=cKDTree(anchors)
    held=[]
    for p,d in zip(anchors,tree.query(anchors,k=2)[0][:,1]):
        if d<25:
            continue
        center=measure(ref,*p)
        if center is not None:
            held.append(center)
    if args.mask:
        held=held[::3]
        masked(args.cli,paths[0],held,work/'reference.fit')
    print('Independent reference stars',len(held))
    assert len(held)>=8
    residuals=[]
    turns=0
    misses=[]
    audit=[]
    for j in range(1,len(paths)):
        if args.split=='sample' and j not in (16,48,80,112,144,176,177,178,192,208,240,272,304,336,352):
            continue
        a=read(paths[j])
        b=highpass(a)
        direct,delta=match(b,fixed)
        reverse,inverted=match(b[::-1,::-1],fixed)
        turned=reverse>direct
        row=rows[j]
        ok=max(direct,reverse)>=0.25 and abs(direct-reverse)>=0.15
        audit.append([paths[j].name,direct,reverse,row['status'],shifts[j]['status']])
        if not ok:
            misses.append(paths[j].name)
            assert row['status']==shifts[j]['status']=='unmatched'
            continue
        assert row['status']=='matched'
        assert (float(row['a'])<0)==turned
        assert shifts[j]['status']==('rotation' if turned else 'matched')
        turns+=int(turned)
        u,v,dx,dy=map(float,(row['a'],row['b'],row['dx_px'],row['dy_px']))
        targets=detections(a,omitted(args,paths[j]))
        matches=cKDTree(targets)
        pairs=[]
        for x,y in held:
            guess=[x,y]+delta if not turned else np.array([a.shape[1]-1-x,a.shape[0]-1-y])-inverted
            dist,ii=matches.query(guess,k=2)
            if dist[0]>9 or dist[1]<16:
                continue
            center=measure(a,*targets[ii[0]])
            if center is None:
                continue
            pairs.append((x,y,center))
        if args.mask:
            # Compare only the coordinates on the original exposures.
            # The fit on copies sees neither reference nor target apertures.
            test=work/f'light-{j}.fit'
            masked(args.cli,paths[j],[p[2] for p in pairs],test)
            data=subprocess.run([args.cli,'registration','similarity',work/'reference.fit',test],
                                capture_output=True,check=True,timeout=60)
            test.unlink()
            model=list(csv.DictReader(io.StringIO(data.stdout.decode())))[1]
            assert model['status']=='matched' and (float(model['a'])<0)==turned
            u,v,dx,dy=map(float,(model['a'],model['b'],model['dx_px'],model['dy_px']))
        for x,y,center in pairs:
            prediction=[u*x-v*y+dx,v*x+u*y+dy]
            err=np.linalg.norm(center-prediction)
            outer=abs(x-843.5)>422 and abs(y-643.5)>322
            residuals.append([j,x,y,*center,err,outer])
        if j%40==0:
            print('Checked light',j+1,'measurements',len(residuals))
    with open(args.out/'orientation.csv','x') as out:
        writer=csv.writer(out)
        writer.writerow(['file','direct','rotated','similarity','shift'])
        writer.writerows(audit)
    np.savetxt(args.out/'validation.csv',residuals,delimiter=',',header='light_index,x,y,u,v,residual,corner',comments='')
    print('Orientations',len(audit),'half turns',turns,'unreliable',misses)
    assert misses==['hatp16b-275.fit']
    sample=np.array(residuals)
    print('Seconds',round(time.monotonic()-start,2))
    for label,valid in [('all',sample),('before',sample[sample[:,0]<177]),
                        ('after',sample[sample[:,0]>177]),('corners',sample[sample[:,6]==1])]:
        if not valid.size:
            print('No matches',label)
            continue
        error=valid[:,5]
        print(label,len(error),'frames',len(set(valid[:,0])),'RMS',np.mean(error**2)**.5,
              'median p95 max',np.percentile(error,[50,95,100]))
    if args.split=='all':
        assert turns==175
        assert sample.shape[0]>=1000
        assert len(set(sample[:,0]))>=300
        assert np.mean(sample[:,5]**2)**.5<=0.5
        if args.mask:
            # Demand measurable coverage on each side and at the edges.
            for group in (sample[:,0]<177,sample[:,0]>177,sample[:,6]==1):
                assert len(set(sample[group,0]))>=100
                assert np.mean(sample[group,5]**2)**.5<=0.5


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    p=argparse.ArgumentParser()
    p.add_argument('cli',type=Path)
    p.add_argument('raw',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--split',choices=['sample','all'],required=True)
    p.add_argument('--mask',action='store_true')
    args=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='flip-validation-') as tmp:
        experiment(args,Path(tmp))
