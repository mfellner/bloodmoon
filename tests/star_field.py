"""Relative registration of FITS pixels with all positional metadata removed."""
import argparse
from pathlib import Path
import subprocess
import numpy as np
from astropy.io import fits
import field
import omega


def draw(points, peaks, rng, noise=True):
    size=512
    a=np.full((size,size),-15.,dtype='f4')
    if noise:
        a+=rng.normal(0,.1,a.shape)
    for (x,y),power in zip(points,peaks,strict=True):
        if not (6<=x<size-6 and 6<=y<size-6):
            continue
        i,j=int(x),int(y)
        yy,xx=np.mgrid[j-5:j+6,i-5:i+6]
        a[j-5:j+6,i-5:i+6]+=power*np.exp(-((xx-x)**2+(yy-y)**2)/2.8)
    return a


def predicted(rows,xy):
    r=rows[1]
    assert r['status']=='matched' and int(r['matched'])>=32
    assert float(r['fit_rms_px'])<=.5 and float(r['check_rms_px'])<=.5
    coef=np.array([[float(r[k+s]) for k in 'uv'] for s in ('0','x','y','xx','xy','yy')])
    return field.design(xy)@coef


def controls(cli,out):
    rng=np.random.default_rng(86423)
    xy=rng.uniform(15,497,(440,2))
    peak=rng.uniform(10,110,len(xy))
    first=out/'reference.fit'
    f=draw(xy,peak,rng)
    fits.writeto(first,f)
    fixed=np.stack(np.meshgrid(np.linspace(80,432,9),np.linspace(80,432,9)),axis=-1).reshape(-1,2)
    for label,sign,angle,shear,curve,offset in [
            ('dither',1,0.,0.,0.,[28.5,-13.75]),
            ('turn',1,1.23,.09,1.,[15.,3.]),
            ('mirror',-1,-.82,-.075,.65,[-9.,25.]),
            ('flip',1,np.pi,.01,.2,[2.,-3.])]:
        def transform(x):
            a,b=np.cos(angle),np.sin(angle)
            base=x-256
            u,v=(base/256).T
            nonlinear=curve*np.column_stack([4*u*u+1.5*u*v,-3*v*v+2*u*v])
            return 256+base@np.array([[a*sign,b*sign],[-b,a]])@np.array(
                [[1+shear,.05*curve],[-.015*curve,1-shear]])+nonlinear+offset
        p=out/(label+'.fit')
        fits.writeto(p,draw(transform(xy[9:]),peak[9:]*1.3,rng))
        rows,elapsed,rss=field.table(cli,'star-field',first,p)
        actual=predicted(rows,fixed)
        target=transform(fixed)
        mask=((target>6)&(target<506)).all(axis=1)
        rms=omega.rms(np.linalg.norm((actual-target)[mask],axis=1))
        print(label,rows[1]['matched'],rows[1]['model'],rms,elapsed,rss,flush=True)
        assert rms<.1
        assert field.table(cli,'star-field',first,p)[0]==rows
        assert subprocess.run([cli,'registration','field',first,p],capture_output=True,timeout=60).returncode==1

    grid=np.stack(np.meshgrid(np.arange(16,512,24),np.arange(16,512,24)),axis=-1).reshape(-1,2)
    lattice=draw(grid,np.ones(len(grid))*50,rng,False)
    # A translated second copy and a half-turn symmetry can both admit
    # multiple geometrically impeccable but contradictory registrations.
    clump=rng.uniform([18,30],[224,476],(180,2))
    brightness=rng.uniform(30,130,len(clump))
    double=draw(np.vstack([clump,clump+[260.,0.]]),np.tile(brightness,2),rng,False)
    opposed=draw(np.vstack([clump,512-clump]),np.tile(brightness,2),rng,False)
    for label,frame in [('none',np.zeros_like(f)),('strip',np.where(np.indices(f.shape)[1]<55,f,0)),
                        ('shuffle',rng.permutation(f.ravel()).reshape(f.shape)),
                        ('other',draw(rng.uniform(8,504,xy.shape),peak,rng)),
                        ('grid',lattice),('double',double),('opposed',opposed)]:
        path=out/(label+'.fit')
        fits.writeto(path,frame)
        ref=path if label in ('grid','double','opposed') else first
        for mode,key in [('star-field','status'),('star-pairs','role')]:
            rows,_,_=field.table(cli,mode,ref,path)
            assert rows[-1][key]=='unmatched' and None not in rows[-1].values(),(label,mode)
    malformed=out/'truncated.fits'
    malformed.write_bytes(first.read_bytes()[:2900])
    assert subprocess.run([cli,'registration','star-field',first,malformed],
                          capture_output=True,timeout=60).returncode==1
    print('Blank, sparse, unrelated, grid, duplicated, symmetric, shuffled and truncated controls passed',flush=True)


def seed_exclusions(folder):
    # The Blood detector seeds from strict 7 x 7 peaks above the histogram
    # median plus 2.5 sigma. Exclude a superset, with an extra bin of margin.
    from scipy.ndimage import maximum_filter
    data=fits.getdata(folder/'input.fit')
    low=np.median(data)+2.4*np.std(data,dtype=np.float64)-np.ptp(data)/65535
    peaks=np.argwhere((data==maximum_filter(data,size=7)) & (data>low))
    return peaks[:,::-1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cli',type=Path)
    parser.add_argument('sources',type=Path)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--split',choices=['synthetic','development','validation'],default='synthetic')
    parser.add_argument('--fetch',action='store_true')
    args=parser.parse_args()
    cli=args.cli.resolve(strict=True)
    root=args.destination.resolve()
    root.mkdir()
    print('CLI SHA-256',omega.sha(cli),'harness',omega.sha(__file__),flush=True)
    if args.split=='synthetic':
        controls(cli,root)
        return
    dev=args.split=='development'
    field.read_images(args.sources,root,dev,args.fetch)
    pairs=field.DEVELOPMENT if dev else field.VALIDATION
    originals={}
    for name in sorted(set(k for pair in pairs for k in pair)):
        folder=root/name
        original=folder/'input.fit'
        saved=folder/'solved.fit'
        original.rename(saved)
        # Only the SCI array is provided. No hints in the header, file or environment.
        data=fits.getdata(saved)
        fits.writeto(original,data)
        assert len(fits.getheader(original))<=6
        np.testing.assert_array_equal(fits.getdata(original),data)
        originals[original]=omega.sha(original)
    coverage=np.zeros(4,dtype=int)
    passed=[]
    for a,b in pairs:
        rows,_,_=field.table(cli,'star-field',root/a/'input.fit',root/b/'input.fit')
        if rows[1]['status']!='matched':
            print(a,b,'unmatched',flush=True)
            passed.append(False)
            continue
        passed.append(field.trial(cli,root,a,b,coverage,modes=('star-field','star-pairs'),
                                  seed_exclusions=seed_exclusions))
    assert all(omega.sha(k)==v for k,v in originals.items())
    print('Corner totals',coverage,'results',passed,flush=True)
    assert (coverage>0).all() and all(passed)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
