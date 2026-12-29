"""Preserve original Bayer measurements and reject mixed interpolation tiles."""
import argparse
from pathlib import Path

from astropy.io import fits
import numpy as np
from scipy import ndimage

from apophis_means import ulps
from dslr_registration import read_report
from registered_color import catalogue, planes, recover, sha, write
from solved_checkpoint import run


def check(old,new,root):
    root.mkdir()
    images = catalogue()[0]
    files = []
    header = fits.Header({'BAYERPAT':'GBRG','ROWORDER':'TOP-DOWN','EXPTIME':300.})
    for i in [0,6,9,15]:
        path = root/f'light-{i:02}.fit'
        # Signed samples in the background, distinct from the planted peaks.
        images[i][12,19] = -70.
        fits.writeto(path,images[i],header)
        path.chmod(0o400)
        files.append(path)
    sources = list(map(sha,files))
    reports = [run(cli,root,'registration','similarity',*files).stdout for cli in (old,new)]
    assert reports[0] and reports[0]==reports[1]
    report = root/'registration.csv'
    report.write_bytes(reports[0])
    transforms = read_report(report,len(files))
    table = []
    for i,cli in enumerate((old,new)):
        direct = root/f'mean-{i}.fit'
        run(cli,root,'stack','mean',direct,'--similarity',*files)
        frame,head = fits.getdata(direct,header=True)
        assert frame.shape==(3,768,768) and np.isfinite(frame).all()
        assert 'BAYERPAT' not in head and head['ROWORDER']=='TOP-DOWN'
        total = np.zeros_like(frame,dtype='f8')
        counts = np.zeros_like(frame,dtype='i4')
        for path,(a,b,x,y) in zip(files,transforms,strict=True):
            rgb = (planes,recover)[i](fits.getdata(path).astype('f4'))
            for c,channel in enumerate(rgb):
                sampled = ndimage.affine_transform(channel,[[a,b],[-b,a]],[y,x],
                                                   order=1,mode='constant',cval=np.nan,prefilter=False)
                good = np.isfinite(sampled)
                counts[c] += good
                np.add(total[c],sampled,out=total[c],where=good)
        assert counts.min()>=1
        worst = int(ulps(frame,(total/counts).astype('f4')).max())
        print('Native',i,'worst ULP',worst,flush=True)
        assert worst<=1
        manual = root/f'manual-{i}.fit'
        run(cli,root,'process',files[0],manual,'debayer=auto')
        np.testing.assert_array_equal(fits.getdata(manual),planes(images[0]))
        key = root/f'set-{i}.bmresume'
        first = root/f'resumed-{i}.fit'
        run(cli,root,'resume','mean',key,first,'--similarity',*files)
        assert sha(first)==sha(direct)
        tiles = sorted(root.glob(key.name+'.tile.*'))
        assert len(tiles)>=3
        # The manifest is opaque. Changing the sampler must invalidate it.
        if i:
            assert key.read_bytes()!=(root/'set-0.bmresume').read_bytes()
        missing = tiles.pop(len(tiles)//2)
        expected = sha(missing)
        missing.unlink()
        members = [key]+tiles
        stored = list(map(sha,members))
        unsafe = root/'unsafe.fit'
        failure = run((old,new)[1-i],root,'resume','mean',key,unsafe,'--similarity',*files,status=1)
        assert b'matching source' in failure.stderr
        assert not unsafe.exists() and not missing.exists()
        assert list(map(sha,members)) == stored
        replay = root/f'complete-{i}.fit'
        run(cli,root,'resume','mean',key,replay,'--similarity',*files)
        assert sha(replay)==sha(direct) and sha(missing)==expected
        assert list(map(sha,members))==stored
        table.append(dict(cli=sha(cli),direct=sha(direct),manual=sha(manual),samples=int(frame.size),
                          worst_ulp=worst,tiles=len(tiles)+1,negatives=int((frame<0).sum())))
    assert table[0]['direct']!=table[1]['direct'] and table[0]['manual']==table[1]['manual']
    assert sources==list(map(sha,files))
    # Neither unregistered mosaics nor already decoded colors change keys.
    for name,group,options in [('raw',files,[]),('rgb',[root/f'manual-{i}.fit' for i in range(2)],
                                                       ['--similarity'])]:
        key = root/(name+'.bmresume')
        for i,cli in enumerate((old,new)):
            run(cli,root,'resume','mean',key,root/f'{name}-{i}.fit',*options,*group)
        assert sha(root/f'{name}-0.fit')==sha(root/f'{name}-1.fit')
    write(root/'replay.json',dict(inputs=sources,registration=sha(report),versions=table))
    print('Both mixed resumes refused. Both producers recovered. Manual Debayer and other keys unchanged.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for k in ('old','new','root'):
        arg.add_argument(k,type=Path)
    a = arg.parse_args()
    check(a.old.resolve(),a.new.resolve(),a.root.resolve())
