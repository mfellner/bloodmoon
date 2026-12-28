"""Reproduce the matched Canon M17 detector-grid test with local copies."""
import argparse
from collections import defaultdict
from pathlib import Path
import re
import shutil
import subprocess
import time

from astropy.io import fits
import numpy as np
import rawpy

from dslr import M17, sha


def choose(split):
    inputs = defaultdict(list)
    for r in M17:
        if split not in ('combined', r['split']):
            continue
        if r['role']=='bias' and r['ISO']!=200:
            continue
        name = r['FileName']
        assert re.fullmatch(r'IMG_[0-9]{4}\.CR2', name)
        inputs[r['role']].append(name)
    return {role:inputs[role] for role in ('bias','dark','flat','light')}


def originals(raw):
    assert len(M17)==58
    for r in M17:
        assert re.fullmatch(r'IMG_[0-9]{4}\.CR2', r['FileName'])
        assert sha(raw/r['FileName']) == r['sha256']
    print('All 58 original digests verified',flush=True)


def run(root, label, cmd):
    t = time.monotonic()
    log = root/(label+'.log')
    with log.open('xb') as f:
        proc = subprocess.run(['/usr/bin/time','-l',*cmd], cwd=root,
                              stdout=f, stderr=subprocess.STDOUT, timeout=1200)
    elapsed = time.monotonic()-t
    value = re.search(rb'(\d+)\s+maximum resident set size',log.read_bytes())
    print(label,'exit',proc.returncode,'seconds',round(elapsed,3),
          'peak bytes',int(value[1]) if value else None,flush=True)
    proc.check_returncode()
    assert value
    return elapsed


def prepare(root, raw, inputs):
    root.mkdir()
    (root/'work').mkdir()
    (root/'trim').mkdir()
    script = ['requires 1.4.0','set32bits','setcpu 1']
    for role, names in inputs.items():
        (root/role).mkdir()
        for name in names:
            dup = root/role/name
            shutil.copyfile(raw/name,dup)
            dup.chmod(0o400)
        script.extend(['cd '+role,'convert '+role+' -out=../work','cd ../work',
                       'seqcrop '+role+' 10 4 5616 3744 -prefix=trim_', 'cd ..'])
    script.extend(['cd work','stack trim_bias median -nonorm -out=bias_m',
                   'stack trim_dark median -nonorm -out=dark_m',
                   'calibrate trim_flat -bias=bias_m.fit -cfa',
                   'stack pp_trim_flat median -nonorm -out=flat_m',
                   'calibrate trim_light -dark=dark_m.fit -flat=flat_m.fit -cfa',
                   'stack pp_trim_light mean 0 0 -nonorm -out=raw_master'])
    (root/'check.ssf').write_text('\n'.join(script)+'\n')
    (root/'siril.cfg').write_text('')


def commands(root, cli, siril, inputs, siril_first):
    names = [root/role/name for role,names in inputs.items() for name in names]
    roles = ''.join(role[0].upper()*len(group) for role,group in inputs.items())
    print('Controls',roles,flush=True)
    def blood():
        first=run(root,'batch',[cli,'batch','trim','{name}.fits','trimsec','--',*names])
        second=run(root,'mean',[cli,'calibrate',roles,'mean','bm_raw.fit',
                                 *[root/'trim'/(p.stem+'.fits') for p in names]])
        print('Blood seconds through master',round(first+second,3),flush=True)
        run(root,'reopen',[cli,'info','bm_raw.fit'])
    def compare():
        run(root,'siril',[siril,'-d',root,'-i',root/'siril.cfg','-s',root/'check.ssf'])
    for step in ((compare,blood) if siril_first else (blood,compare)):
        step()
    for folder in ('work','trim'):
        n = sum(p.stat().st_size for p in (root/folder).rglob('*') if p.is_file() and not p.is_symlink())
        print(folder,'bytes',n,'excluding input copies and links')
    print('Blood output bytes',(root/'bm_raw.fit').stat().st_size,flush=True)


def image(path):
    data,h = fits.getdata(path,header=True)
    assert data.shape == (3744,5616)
    return data[::-1] if h.get('ROWORDER')=='BOTTOM-UP' else data


def verify(root, inputs):
    # Derive the crop from the recorded sensor bounds. Check both tools
    # directly against LibRaw, before comparing their calibrated outputs.
    data = {}
    count = 0
    for role,names in inputs.items():
        for i,name in enumerate(names):
            p = root/'trim'/(Path(name).stem+'.fits')
            assert fits.getheader(p)['BAYERPAT']=='GBRG'
            assert 'DATE-OBS' not in fits.getheader(p)
            a = image(p)
            with rawpy.imread(str(root/role/name)) as ref:
                np.testing.assert_array_equal(a,ref.raw_image[56:3800,168:5784])
            np.testing.assert_array_equal(a,image(root/'work'/f'trim_{role}_{i+1:05d}.fit'))
            count+=a.size
        if role=='light':
            continue
        frames = [image(root/'trim'/(Path(name).stem+'.fits')) for name in names]
        master = np.empty_like(a,dtype='f4')
        for row in range(0,len(a),96):
            sl = slice(row,row+96)
            block = np.stack([f[sl] for f in frames]).astype('f8')
            master[sl] = np.median(block, axis=0, overwrite_input=True)
        del frames
        if role=='flat':
            master -= data['bias']
        data[role] = master
        ref = image(root/'work'/(role+'_m.fit')).astype('f8')*65535.
        print(role,'versus Siril max absolute ADU',abs(master-ref).max(),
              'mean ADU',master.mean(dtype='f8'),ref.mean(),flush=True)
    flat = data['flat']
    assert np.min(flat)>0
    divisor = (flat.astype('f8')/flat.mean(dtype='f8')).astype('f4')
    bm = image(root/'bm_raw.fit')
    assert fits.getheader(root/'bm_raw.fit')['BAYERPAT']=='GBRG'
    final = image(root/'work/raw_master.fit').astype('f8')*65535.
    expected = np.zeros_like(divisor,dtype='f8')
    total = np.zeros_like(expected)
    nonzero = np.zeros_like(divisor,dtype='u2')
    for i,name in enumerate(inputs['light']):
        light = image(root/'trim'/(Path(name).stem+'.fits')).astype('f4')
        expected += (light-data['dark'])/divisor
        pp = image(root/'work'/f'pp_trim_light_{i+1:05d}.fit').astype('f8')*65535.
        total += pp
        nonzero += pp!=0
    n = len(inputs['light'])
    reference = (expected/n).astype('f4')
    print('Raw sensor crops',count,'calibrated mean',bm.size,'unequal',
          np.count_nonzero(reference!=bm),'SHA-256',sha(root/'bm_raw.fit'),flush=True)
    np.testing.assert_array_equal(bm,reference)
    signed = total/n
    print('Negative pixels, Blood, Siril final and Siril signed mean',
          int((bm<0).sum()),int((final<0).sum()),int((signed<0).sum()),flush=True)
    pos = (bm>200)&(bm<12000)
    assert pos.any()
    scale = np.median(signed[pos]/bm[pos])
    print('Fitted Siril scale from signed mean',float(scale), flush=True)
    for label,delta in [('Final raw',final-bm),('Final scale removed',final/scale-bm),
                        ('Signed scale removed',signed/scale-bm),
                        ('Final minus zero-omitting model',final-np.maximum(total/np.maximum(nonzero,1),0))]:
        error = abs(delta)
        print(label,'ADU mean, p95, max',float(error.mean()),float(np.quantile(error,.95)),
              float(error.max()),flush=True)


def main():
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('cli','siril','raw','output'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--split',choices=['development','validation','combined'],default='development')
    parser.add_argument('--siril-first',action='store_true')
    parser.add_argument('--verify-only',action='store_true')
    args=parser.parse_args()
    raw,root = args.raw.resolve(),args.output.resolve()
    inputs = choose(args.split)
    originals(raw)
    if not args.verify_only:
        prepare(root,raw,inputs)
        commands(root,args.cli.resolve(),args.siril.resolve(),inputs,args.siril_first)
    verify(root,inputs)
    originals(raw)


if __name__=='__main__':
    main()
