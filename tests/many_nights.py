"""Scale cross-midnight calibration groups on fixed synthetic sensors."""
import argparse
from datetime import datetime, timedelta
import json
from pathlib import Path
import statistics
import subprocess
import tempfile
import time

from astropy.io import fits
import numpy as np

from large_calibration import digest
from stream_output import measured
from weighted_night import reference

METHODS = '--masters=median:median:median:night'
ROLES = 'LLBDF'


def prepare(root, height=1024, width=1024, count=10):
    rng = np.random.default_rng(856108)
    yy,xx = np.indices((height,width),dtype='i4')
    stars = np.zeros_like(xx,dtype='f4')
    sy,sx = np.mgrid[-5:6,-5:6]
    for k in range(72):
        x,y = rng.integers(10,(width-10,height-10))
        stars[y-5:y+6,x-5:x+6] += np.round(8*(8000-80*k)*np.exp(-(sx*sx+sy*sy)/4))/8
    files,truth = [],[]
    for group in range(count):
        clock = datetime(2026,1,1,23,58)+timedelta(days=group)
        bias = (500+3*group+(2*xx+yy)%5).astype('f4')
        thermal = (20+group+(yy+xx)%7).astype('f4')
        flat = (1+np.where((xx+yy+group)%2==0,-.25,.25)).astype('f4')
        data = []
        for n in (2,5):
            values = 1100+group*11+n+stars+rng.integers(-32,33,xx.shape).astype('f4')/8
            values[0,:20] = -100+group
            raw = values*flat+bias*n+thermal
            data.append(raw)
            truth.append(((raw-n*bias-thermal)/(flat.astype('f8')/flat.mean(dtype='f8')).astype('f4')).astype('f4'))
        data.extend([bias,thermal+bias,flat*1024+bias])
        for i,(pixels,reads) in enumerate(zip(data,(2,5,1,1,1),strict=True)):
            header = fits.Header({'OBJECT':'M42','FILTER':'Ha','INSTRUME':'synthetic',
                                'DATE-OBS':(clock+timedelta(seconds=[0,180,-20,-240,-60][i])).isoformat(),
                                'EXPTIME':[120,120,0,120,1][i], 'GAIN':3, 'CCDSTEMP':-10,
                                'CCDSUM':'1 1','SUBREAD':reads>1,'NSUBREAD':reads})
            header['OBSTYPE'] = ['EXPOSE','EXPOSE','BIAS','DARK','SKYFLAT'][i]
            path = root/f'group-{group}-{i}.fit'
            fits.writeto(path,pixels,header)
            path.chmod(0o400)
            files.append(path)
    return files,np.stack(truth)


def command(paths,mode,extra=(),method=METHODS):
    options = ['--align'] if mode=='mean' else []
    return ['calibrate',ROLES*(len(paths)//5),mode,'out.fit',method,*extra,*options,*paths]


def measure(cli, root, paths, mode, check, extra=()):
    target = root/'out.fit'
    start = time.monotonic()
    rss = measured(cli,command(paths,mode,extra),root)
    elapsed = time.monotonic()-start
    sha = digest(target)
    if isinstance(check,str):
        assert sha == check
    else:
        data = fits.getdata(target).astype('f4')
        np.testing.assert_array_max_ulp(data,check,maxulp=1)
        print('NumPy',mode,len(paths)//5,'max abs',float(abs(data-check).max()),flush=True)
    target.unlink()
    return (sha, elapsed, rss)


def boundaries(cli, root, prior=None):
    paths,truth = prepare(root,height=509,width=517,count=3)
    originals = [digest(p) for p in paths]
    target = root/'out.fit'
    def run(binary,extra=()):
        args = command(paths,'mean',extra)
        args[args.index('--align')] = '--track=1,0'
        return [binary,*args]
    total = np.zeros_like(truth[0],dtype='f8')
    counts = np.zeros_like(total)
    for k,data in enumerate(truth):
        width = data.shape[1]-k
        total[:,:width] += data[:,k:]
        counts[:,:width] += 1
    expected = (total/counts).astype('f4')
    reference_sha = None
    for binary in ([prior,cli] if prior else [cli]):
        subprocess.run(run(binary),cwd=root,check=True,timeout=60)
        np.testing.assert_array_max_ulp(fits.getdata(target).astype('f4'),expected,maxulp=1)
        if reference_sha:
            assert digest(target)==reference_sha
        reference_sha = digest(target)
        target.unlink()

    for key,value in [('FILTER','OIII'),('DATE-OBS','2026-01-21T11:58:00')]:
        header = fits.getheader(paths[4])
        header[key] = value
        different = root/(key+'.fit')
        fits.writeto(different,fits.getdata(paths[4]),header)
        args = run(cli)
        args[args.index(paths[4])] = different
        p = subprocess.run(args,cwd=root,capture_output=True,timeout=30)
        # A valid timestamp on a different night leaves the first group
        # without its required flat. An invalid date is a different error.
        reason = b'filter' if key=='FILTER' else b'include flat frames for this group'
        assert p.returncode==1 and not target.exists() and reason in p.stderr.lower(),p.stderr[:220]
    print('Wrong filter and date rejected, edge and short tile exact',reference_sha,flush=True)
    assert originals==[digest(p) for p in paths]


def restart(cli,root,paths,expected):
    check = 'partial.bmresume'
    target = root/'out.fit'
    args = [cli,*command(paths,'weighted',['--checkpoint='+check])]
    tile = root/(check+'.tile.0')
    with subprocess.Popen(args,cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE) as child:
        try:
            stop = time.monotonic()+60
            while not tile.exists():
                assert child.poll() is None and time.monotonic()<stop
                time.sleep(.001)
            child.kill()
            assert child.wait(timeout=10)<0 and not target.exists()
        finally:
            if child.poll() is None:
                child.kill()
    original = tile.read_bytes()
    altered = bytearray(original)
    altered[33] ^= 1
    tile.write_bytes(altered)
    proc = subprocess.run(args,cwd=root,capture_output=True,timeout=90)
    assert proc.returncode==1 and not target.exists() and tile.read_bytes()==altered
    tile.write_bytes(original)
    before = {p:digest(p) for p in root.glob(check+'.tile.*') if p.suffix[1:].isdigit()}
    subprocess.run(args,cwd=root,check=True,timeout=90)
    assert digest(target)==expected and all(digest(p)==sha for p,sha in before.items())
    target.unlink()
    print('Restart exact, retained',len(before),'completed tiles',flush=True)


def bench(cli,root):
    paths,truth = prepare(root)
    originals = [digest(p) for p in paths]
    records = {}
    failed = []
    for mode in ('weighted','mean'):
        for nights in (1,10):
            data = truth[:2*nights]
            expected = (data.mean(axis=0,dtype='f8').astype('f4') if mode=='mean'
                        else reference(data[:,None])[0])
            group = paths[:5*nights]
            sha = measure(cli,root,group,mode,expected)[0]
            print('Warm',mode,nights,sha,flush=True)
            records[f'{mode}-{nights}'] = {'sha':sha,'seconds':[],'rss':[]}
        for j in range(5):
            for nights in ((1,10) if j%2==0 else (10,1)):
                row = records[f'{mode}-{nights}']
                _,elapsed,rss = measure(cli,root,paths[:5*nights],mode,row['sha'])
                row['seconds'].append(elapsed)
                row['rss'].append(rss)
        for nights in (1,10):
            row = records[f'{mode}-{nights}']
            print(mode,nights,'median min max seconds',
                  *[round(f(row['seconds']),5) for f in (statistics.median,min,max)],
                  'peak bytes',*[f(row['rss']) for f in (statistics.median,min,max)],flush=True)
        for f in (statistics.median,max):
            if f(records[mode+'-10']['rss']) >= 1.1*f(records[mode+'-1']['rss']):
                failed.append(mode+' '+f.__name__)
        for _ in range(2):
            measure(cli,root,paths,mode,records[mode+'-10']['sha'],['--checkpoint='+mode+'.bmresume'])
    restart(cli,root,paths,records['weighted-10']['sha'])
    assert originals==[digest(p) for p in paths]
    return records,failed


def fixture(cli,root):
    root.mkdir()
    paths,_ = prepare(root)
    for mode in ('weighted','mean'):
        subprocess.run([cli,*command(paths,mode)],cwd=root,check=True,timeout=90)
        (root/'out.fit').rename(root/(mode+'.fit'))
    with (root/'report.csv').open('xb') as out:
        subprocess.run([cli,'registration','shift','--roles='+ROLES*10,METHODS,*paths],
                       cwd=root,stdout=out,check=True,timeout=90)


def mac(root):
    import turns
    paths = [root/f'group-{day}-{i}.fit' for day in range(10) for i in range(5)]
    originals = [digest(p) for p in paths]
    with tempfile.TemporaryDirectory() as work:
        app = Path(work)/'build'
        turns.build(turns.ROOT,app)
        for size in ('--default','--compact'):
            print('Mac',size,flush=True)
            actual,_ = turns.trial(app/'measure',paths,'retry',size)
            assert actual == digest(root/'weighted.fit')
    assert originals == [digest(p) for p in paths]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cli',type=Path)
    parser.add_argument('summary',type=Path)
    parser.add_argument('--baseline',type=Path)
    parser.add_argument('--prior',type=Path,help='Compare moving coordinates with an earlier CLI')
    parser.add_argument('--mac',type=Path,help='Time the Mac worker on an existing ten-night fixture')
    parser.add_argument('--fixture',type=Path,help='Create a new fixture for browser and native tests')
    opts = parser.parse_args()
    if opts.fixture:
        fixture(opts.cli.resolve(),opts.fixture.resolve())
    with tempfile.TemporaryDirectory() as work:
        boundaries(opts.cli.resolve(),Path(work),opts.prior.resolve() if opts.prior else None)
    with tempfile.TemporaryDirectory() as work:
        records,failed = bench(opts.cli.resolve(),Path(work))
    with opts.summary.open('x') as out:
        json.dump(records,out,indent=2)
    if opts.baseline:
        before = json.loads(opts.baseline.read_text())
        assert before.keys()==records.keys()
        for key in before:
            assert before[key]['sha']==records[key]['sha']
    assert not failed, failed
    if opts.mac:
        mac(opts.mac.resolve())


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
