"""Interrupt an isolated M101 calibration job, then measure verified recovery."""
import argparse
import json
from pathlib import Path
import signal
import statistics
import subprocess
import time

from teide import CATALOG, METHODS, SHAPE, measure, reduced_files, select, sha256

# Deterministic combined-B detector mean from the independent Tenerife audit.
EXPECTED = 'f0f7aea42c70b12c1914ceddff588d2932b4672dee59ec57aa24afbb14d697af'


def interrupt(work, cli, command):
    target = work/'incomplete.fit'
    start = time.monotonic()
    with (work/'interrupt.log').open('xb') as log:
        with subprocess.Popen([cli, *command(target)], cwd=work, stdout=log, stderr=subprocess.STDOUT) as child:
            try:
                stop = SHAPE[0]*SHAPE[1]*4//2
                while child.poll() is None:
                    if time.monotonic()-start > 600:
                        raise TimeoutError('No half-stack within ten minutes')
                    saved = sum(f.stat().st_size for f in work.glob('night.bmresume.tile.*')
                                if f.suffix[1:].isdigit())
                    if saved >= stop:
                        break
                    time.sleep(.025)
                assert child.poll() is None
                child.kill()
                assert child.wait(timeout=10) == -signal.SIGKILL
            finally:
                if child.poll() is None:
                    child.kill()
    assert not target.exists()
    tiles = {f:sha256(f) for f in work.glob('night.bmresume.tile.*') if f.suffix[1:].isdigit()}
    assert tiles and stop <= sum(f.stat().st_size for f in tiles) < stop*2
    print('Interrupted after',len(tiles),'tiles in',round(time.monotonic()-start,3),'seconds')
    return tiles


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline',type=Path)
    parser.add_argument('cli',type=Path)
    parser.add_argument('crops',type=Path,help='Work tree from tests/teide.py --split combined')
    parser.add_argument('work',type=Path,help='New directory for this experiment')
    parser.add_argument('--pairs',type=int,default=5)
    args=parser.parse_args()
    baseline,cli,crops,work=(p.resolve() for p in (args.baseline,args.cli,args.crops,args.work))
    assert 0 <= args.pairs <= 100
    assert sha256(CATALOG)=='6d268505d69cbaa3b5ecf8c079aa55988135e1bc2eccda210f558c6cbf837ab3'
    rows=select(json.loads(CATALOG.read_text()),'combined','B')
    files=reduced_files(crops,rows)
    roles=''.join(row['role'] for row in rows)
    assert len(files)==65 and len(set(files))==65 and roles.count('L')==20
    assert sha256(crops/'combined-B'/'master.fit')==EXPECTED
    before=[sha256(f) for f in files]
    work.mkdir()

    def command(target):
        return ['calibrate',roles,'mean',target,METHODS,'--checkpoint=night.bmresume',*files]

    def reject(label,argv):
        target=work/argv[3]
        measure(cli,work,label,argv,expected=1)
        assert not target.exists() and b'new .bmresume' in (work/(label+'.log')).read_bytes()

    def check(binary,name):
        target=work/(name+'.fit')
        duration,peak=measure(binary,work,name,command(target))
        assert sha256(target)==EXPECTED
        if name!='resumed':
            target.unlink()
        return duration,peak

    print('CLI SHA-256',sha256(baseline),sha256(cli))
    tiles=interrupt(work,baseline,command)
    stale=command('stale.fit')
    stale[-1],stale[-2]=stale[-2],stale[-1]
    reject('reordered',stale)
    first=work/'night.bmresume.tile.0'
    assert first in tiles
    original=first.read_bytes()
    altered=bytearray(original)
    altered[len(altered)//2]^=1
    try:
        first.write_bytes(altered)
        reject('damage',command('damaged.fit'))
    finally:
        first.write_bytes(original)
    check(cli,'resumed')
    assert all(sha256(f)==v for f,v in tiles.items())
    measure(cli,work,'reopen',['info','resumed.fit'])
    complete={f:sha256(f) for f in work.glob('night.bmresume*') if f.is_file()}
    print('Verified bytes',sum(f.stat().st_size for f in complete),'result',EXPECTED)
    trials={'before':[], 'after':[]}
    peaks=[]
    if args.pairs:
        for i in range(args.pairs+1):
            order=[('before',baseline),('after',cli)]
            if i%2==0:
                order.reverse()
            for label,binary in order:
                duration,peak=check(binary,label+str(i))
                if i:
                    trials[label].append(duration)
                    if label=='after':
                        peaks.append(peak)
        old,new=(statistics.median(trials[k]) for k in ('before','after'))
        print('Paired medians',round(old,3),round(new,3),'peak bytes',max(peaks),
              'relative decrease',round(100*(1-new/old),2),'%')
        print('Times',trials)
    assert all(sha256(f)==v for f,v in complete.items())
    assert before==[sha256(f) for f in files]
    print('All crop and checkpoint hashes retained')


if __name__=='__main__':
    main()
