"""Compare six and sixty light replays using matched images and fresh CLI processes."""
import argparse
from pathlib import Path
import statistics
import subprocess
import tempfile

import field_stack
import omega
from joint_scale import repetitions


def trials(old,new,files,folder,mode):
    samples={}
    for count in (6,60):
        saved=None
        for rep in range(6):
            order=[('old',old),('new',new)]
            for label,cli in order[::(-1 if rep%2 else 1)]:
                target=folder/f'{label}-{count}-{rep}.fit'
                seconds,rss=field_stack.run(cli,'stack',mode,target,'--joint-field',*files[:count])
                check=omega.sha(target)
                if saved is None:saved=check
                assert check==saved
                if rep:
                    print(count,rep,label,seconds,rss,flush=True)
                    samples.setdefault((count,label),[]).append((seconds,rss))
        print(count,mode,'SHA-256',saved,flush=True)
        for label in ('old','new'):
            sec,rss=zip(*samples[count,label])
            print(count,label,'median and range',statistics.median(sec),(min(sec),max(sec)),
                  statistics.median(rss),(min(rss),max(rss)),flush=True)
        for method in ('joint-pairs','joint-field'):
            def report(cli):
                return subprocess.check_output([cli,'registration',method,*files[:count]],timeout=90)
            assert report(old)==report(new)
    med=lambda count:statistics.median(v[1] for v in samples[count,'new'])
    print('Peak RSS median growth without manifest adjustment',round(med(60)/med(6)-1,5))
    assert med(60)<1.1*med(6)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for name in ('baseline','cli','observations'):
        arg.add_argument(name,type=Path)
    arg.add_argument('--mode',choices=('mean','weighted','median','sigma','trim','max','rejection','min','sum'),default='mean')
    args=arg.parse_args()
    with tempfile.TemporaryDirectory() as work, repetitions(args.observations,Path(work),10) as files:
        trials(args.baseline.resolve(),args.cli.resolve(),files,Path(work),args.mode)
