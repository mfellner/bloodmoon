"""Reproduce the single-thread Siril arm64 detector-grid comparison on macOS."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import subprocess
import time

from astropy.io import fits
import numpy as np
import lco


def prepare(root, raw, selected):
    if shutil.disk_usage(root.parent).free < 40*2**30:
        raise OSError('Use a volume with at least 40 GiB free')
    root.mkdir()
    (root/'work').mkdir()
    (root/'test.cfg').touch()
    commands = ['requires 1.4.0','set32bits','setcpu 1']
    for role, name in zip('BDFL',['bias','dark','flat','light']):
        (root/name).mkdir()
        rows = [r for r in selected if r['role']==role]
        for k,r in enumerate(rows,1):
            # Leave every original outside the Siril workspace.
            target = root/name/f'frame{k:05}.fits.fz'
            shutil.copyfile(lco.source(raw,r),target)
            target.chmod(0o400)
            assert lco.sha256(target)==r['sha256']
        # The crop is measured from the displayed top in Siril. Check
        # storage rows independently before comparing any output.
        commands.extend([f'cd {name}', f'convert {name} -out=../work','cd ../work',
                         f'seqcrop {name} 24 0 9552 6388 -prefix=trim_', 'cd ..'])
    commands.extend(['cd work', 'stack trim_bias median -nonorm -out=bias_m',
                     'stack trim_dark median -nonorm -out=dark_m',
                     'calibrate trim_flat -bias=bias_m.fit',
                     'stack pp_trim_flat median -nonorm -out=flat_m',
                     'calibrate trim_light -dark=dark_m.fit -flat=flat_m.fit',
                     'stack pp_trim_light mean 0 0 -nonorm -out=raw_master'])
    (root/'night.ssf').write_text('\n'.join(commands)+'\n')


def measure(siril, root):
    args = [siril,'-d',root,'-i',root/'test.cfg','-s',root/'night.ssf']
    with (root/'siril.log').open('xb') as log:
        start = time.monotonic()
        result = subprocess.run(['/usr/bin/time','-l',*args],cwd=root,stdout=log,
                                stderr=subprocess.STDOUT,timeout=2400)
        elapsed = time.monotonic()-start
    if result.returncode:
        raise RuntimeError('Check siril.log')
    rss = int(re.search(r'(\d+)\s+maximum resident', (root/'siril.log').read_text())[1])
    size = sum(p.stat().st_size for p in (root/'work').rglob('*') if p.is_file() and not p.is_symlink())
    print('Siril',result.returncode,'seconds',round(elapsed,3),'peak bytes',rss,
          'work tree bytes excluding symlinks',size,flush=True)


def check_crop(root, selected, raw):
    counts = Counter()
    work = root/'work'
    for role, name in zip('BDFL',['bias','dark','flat','light']):
        for k,r in enumerate((r for r in selected if r['role']==role),1):
            photo = fits.getdata(lco.source(raw,r))[34:,24:9576]
            crop = fits.getdata(work/f'trim_{name}_{k:05}.fit')
            assert crop.shape == lco.SHAPE
            np.testing.assert_array_equal(crop,photo)
            counts[role] += crop.size
    print('Input samples agree',counts,sum(counts.values()),flush=True)
    master = fits.getdata(work/'raw_master.fit')
    assert master.shape == lco.SHAPE and np.isfinite(master).all()
    print('Master',master.shape,master.dtype,'range',master.min(),master.max(),
          'negative',np.count_nonzero(master<0),'zeros',np.count_nonzero(master==0),flush=True)


def compare_mean(root, blood):
    # Compare in input ADU. Also show a rescaled diagnostic, explicitly
    # separate from raw errors, to identify differences in final reduction.
    work=root/'work'
    lights=[fits.getdata(f,memmap=True) for f in sorted(work.glob('pp_trim_light_*.fit'))]
    result=fits.getdata(work/'raw_master.fit',memmap=True)
    ref=fits.getdata(blood/'master.fit',memmap=True)
    assert ref.shape==result.shape==lco.SHAPE and len(lights) in (8,9,17)
    grid=(slice(None,None,18),slice(None,None,18))
    valid=ref[grid]>50
    for light in lights:
        valid &= light[grid]!=0
    ratio=float(np.median(result[grid][valid].astype('f8')*65535/ref[grid][valid]))
    print('Display diagnostic scale for Siril relative to Blood Moon',ratio,
          'sample count',int(valid.sum()),flush=True)
    raw=np.empty(lco.SHAPE,dtype='f4')
    corrected=np.empty_like(raw)
    pre=np.empty_like(raw)
    fit=np.empty_like(raw)
    nnegative=0
    nzero=0
    nmissing=0
    bright=0
    high_error=0
    excess=0
    for start in range(0,lco.SHAPE[0],64):
        y=slice(start,start+64)
        tile=np.stack([m[y] for m in lights])
        total=tile.sum(axis=0,dtype='f8')*65535.
        count=np.count_nonzero(tile,axis=0)
        expected=np.maximum(0,total/np.maximum(count,1))
        observed=result[y].astype('f8')*65535
        reference=ref[y].astype('f8')
        full=total/len(lights)
        nnegative+=int((full<0).sum())
        nzero+=int((count==0).sum())
        nmissing+=int(((count!=0)&(count<len(lights))).sum())
        raw[y]=np.abs(observed-reference)
        corrected[y]=np.abs(observed/ratio-reference)
        pre[y]=np.abs(full/ratio-reference)
        white=np.any(tile==1,axis=0)
        bright+=int(white.sum())
        high_error+=int((pre[y]>.01).sum())
        excess+=int(((pre[y]>.01)&~white).sum())
        fit[y]=np.abs(expected-observed)
    print('Signed per-light mean negative',nnegative,'all zero',nzero,
          'some zero and some nonzero',nmissing)
    print('Any calibrated input at unity',bright,'signed mean error >0.01 ADU',high_error,
          'of which no input equals unity',excess,flush=True)
    for name,diff in [('Raw final ADU',raw),('Scale adjusted final ADU',corrected),
                      ('Scale adjusted signed per-light mean',pre),('Zero-omitting clipped model ADU',fit)]:
        print(name,'median, p95, max',np.percentile(diff,[50,95,100]),flush=True)


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('siril',type=Path)
    parser.add_argument('raw',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--split',choices=lco.SPLITS,default='development')
    parser.add_argument('--verify-only',action='store_true')
    parser.add_argument('--blood-output',type=Path)
    args=parser.parse_args()
    raw,root=args.raw.resolve(),args.output.resolve()
    rows=json.loads(lco.MANIFEST.read_text())
    selected=[r for r in rows if r['split']=='calibration' or
              (r['role']=='L' and args.split in (r['split'],'combined'))]
    lco.verify_sources(raw,rows)
    if not args.verify_only:
        prepare(root,raw,selected)
        measure(args.siril.resolve(),root)
    check_crop(root,selected,raw)
    if args.blood_output:
        compare_mean(root,args.blood_output.resolve())
    lco.verify_sources(raw,rows)


if __name__=='__main__':
    main()
