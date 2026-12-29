"""Cross-check summed read arithmetic and scaling with a local Siril CLI."""
import argparse
import os
from pathlib import Path
import shutil
import time
import tempfile

from astropy.io import fits
import numpy as np

from lco import measure, sha256
from sutherland import CHOICE, inventory, selection, check_roster

SCALE = 2**19  # Exact binary conversion, all 5 × 16-bit integers are below one.


def prepare(root, paths, roles, scaled):
    """Use disposable copies or a matched, exactly reversible input scale."""
    if shutil.disk_usage(root.parent).free < 7*2**30:
        raise OSError('Choose a workspace with room for expanded images and work files')
    root.mkdir()
    (root/'work').mkdir()
    (root/'test.cfg').touch()
    commands = ['requires 1.4.0','set32bits','setcpu 1']
    originals = []
    start = time.monotonic()
    for c, name in zip('LBDF',['light','bias','dark','flat']):
        group = [p for p, code in zip(paths,roles,strict=True) if code == c]
        folder = root/name
        folder.mkdir()
        for i, p in enumerate(group,1):
            target = folder/f'frame{i:05}.fits'
            if scaled:
                data, hdr = fits.getdata(p,header=True)
                values = data.astype('f4')/np.float32(SCALE)
                assert np.all((values>=0)&(values<1))
                for key in ('BSCALE','BZERO','CHECKSUM','DATASUM'):
                    hdr.remove(key, ignore_missing=True, remove_all=True)
                fits.writeto(target,values,hdr)
                np.testing.assert_array_equal(fits.getdata(target).astype('f8')*SCALE,data)
            else:
                target = target.with_suffix('.fits.fz')
                shutil.copyfile(p,target)
                assert sha256(target) == sha256(p)
            target.chmod(0o400)
            originals.append(target)
        commands.extend([f'cd {name}', f'convert {name} -out=../work', 'cd ..'])
    commands.extend(['cd work', 'stack bias median -nonorm -out=bias_m',
                     'stack dark median -nonorm -out=dark_m',
                     'calibrate flat -bias=bias_m.fit', 'stack pp_flat median -nonorm -out=flat_m',
                     'load dark_m.fit', *['iadd bias_m.fit']*4, 'save combined',
                     'calibrate light -dark=combined.fit -flat=flat_m.fit',
                     'stack pp_light mean 0 0 -nonorm -out=master'])
    (root/'night.ssf').write_text('\n'.join(commands)+'\n')
    print('Setup seconds',round(time.monotonic()-start,3),'input bytes',
          sum(p.stat().st_size for p in originals),flush=True)
    return originals


def normalization(root):
    """Diagnose the observed calibration scale without changing the saved result."""
    work = root/'work'

    def read(name):
        return fits.getdata(work/name).astype('f8')*SCALE

    bias = read('bias_m.fit')
    dark = read('dark_m.fit')
    flat = read('flat_m.fit')
    pedestal = read('combined.fit')
    np.testing.assert_array_equal(pedestal, dark+4*bias)
    for name, result in [('bias',bias), ('dark',dark), ('flat',flat+bias)]:
        raw = np.stack([fits.getdata(p) for p in (root/name).glob('*.fits')])
        median = np.median(raw,axis=0,overwrite_input=True)*np.float32(SCALE)
        np.testing.assert_array_equal(median,result)
        del raw
    a = read('light_00001.fit')
    cal = read('pp_light_00001.fit')
    good = a!=pedestal
    factor = np.median((cal*flat)[good]/(a-pedestal)[good])
    print('Exact masters. Inferred first-light flat normalization', factor,
          'whole-frame normalization',flat.mean(),'ratio',factor/flat.mean(),flush=True)


def check(root, reference, scale):
    work = root/'work'
    lights = sorted(work.glob('pp_light_*.fit'))
    assert len(lights) in (23,46)
    expected = fits.getdata(reference).astype('f4')
    assert expected.shape == (2400,2400)
    total = np.zeros_like(expected,dtype='f8')
    nonzero = np.zeros_like(expected,dtype='u1')
    for p in lights:
        frame = fits.getdata(p)
        total += frame
        nonzero += frame!=0
    mean = (total/len(lights)*scale).astype('f4')
    direct = fits.getdata(work/'master.fit').astype('f4')*np.float32(scale)
    for name, result in [('mean of calibrated lights',mean),('final stack',direct)]:
        assert result.shape == expected.shape and np.isfinite(result).all()
        print(name, 'range', float(result.min()),float(result.max()),'negative',np.count_nonzero(result<0),
              'zeros',np.count_nonzero(result==0),flush=True)
        if scale != 1:
            delta = np.abs(result.astype('f8')-expected)
            print('Different',np.count_nonzero(delta),'errors ADU p50 p99 max',
                  np.percentile(delta,[50,99,100]), flush=True)
    modeled = (total/np.maximum(nonzero, 1)*scale).astype('f4').clip(min=0)
    print('Final vs calibrated mean', np.count_nonzero(mean!=direct),
          'final vs nonzero mean clipped at 0',np.count_nonzero(modeled!=direct),flush=True)


def run(siril, cli, root, originals, roles, reference, scale, reverse):
    records = {}
    for program in (['siril','blood'] if reverse else ['blood','siril']):
        if program == 'blood':
            records[program] = measure(cli, root, 'blood', ['calibrate',roles,'mean','blood.fit',CHOICE,*originals])
        else:
            prior = os.environ.get('HOME')
            try:
                os.environ['HOME'] = str(root)
                records[program] = measure(siril, root, 'siril', ['-d',root,'-i',root/'test.cfg','-s',root/'night.ssf'])
            finally:
                if prior is None:
                    del os.environ['HOME']
                else:
                    os.environ['HOME'] = prior
    work = root/'work'
    np.testing.assert_array_equal(fits.getdata(root/'blood.fit').astype('f8')*scale, fits.getdata(reference))
    size = sum(p.stat().st_size for p in work.rglob('*') if p.is_file() and not p.is_symlink())
    print('Work bytes Blood Moon', (root/'blood.fit').stat().st_size, 'Siril', size, flush=True)
    return records, fits.getdata(work/'master.fit')


def paired(siril, cli, root, originals, roles, reference, scale, baseline, pairs):
    times = {'blood': [], 'siril': []}
    # Reuse the same read-only test copies. Do not retain duplicate sequences.
    for i in range(pairs):
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            dest = Path(tmp)
            (dest/'work').mkdir()
            (dest/'test.cfg').touch()
            shutil.copyfile(root/'night.ssf', dest/'night.ssf')
            trial_inputs = []
            for p in originals:
                copy = dest/p.relative_to(root)
                copy.parent.mkdir(exist_ok=True)
                copy.hardlink_to(p)
                trial_inputs.append(copy)
            records, actual = run(siril,cli,dest,trial_inputs,roles,reference,scale,i%2==0)
            np.testing.assert_array_equal(actual,baseline)
            for name in times:
                times[name].append(records[name])
            for name in ('blood','siril'):
                shutil.copyfile(dest/(name+'.log'),root/f'{name}-{i+1}.log')
    for name, pairs in times.items():
        for label, values in zip(('seconds','peak bytes'),zip(*pairs)):
            print(name,label,'min median max',min(values),np.median(values),max(values),flush=True)


def trial(siril, cli, root, paths, roles, reference, scaled=False, pairs=0):
    originals = prepare(root, paths, roles, scaled)
    fingerprints = [sha256(p) for p in originals]
    scale = SCALE if scaled else 1
    _, baseline = run(siril,cli,root,originals,roles,reference,scale,False)
    if scaled:
        normalization(root)
    check(root,reference,scale)
    if pairs:
        paired(siril,cli,root,originals,roles,reference,scale,baseline,pairs)
    assert [sha256(p) for p in originals] == fingerprints


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('siril','cli','raw','reference','output'):
        parser.add_argument(arg, type=Path)
    parser.add_argument('--scaled', action='store_true')
    parser.add_argument('--split', choices=['development','validation','combined'],default='development')
    parser.add_argument('--pairs',type=int,default=0,help='Measured pairs following one warm-up per application')
    args=parser.parse_args()
    if args.pairs<0:
        parser.error('pairs must be nonnegative')
    rows=list(inventory(args.raw.resolve(),args.split))
    check_roster(rows,args.split)
    trial(args.siril.resolve(),args.cli.resolve(),args.output.resolve(),*selection(rows),
          args.reference.resolve(),args.scaled,args.pairs)
    assert rows==list(inventory(args.raw.resolve(),args.split))
