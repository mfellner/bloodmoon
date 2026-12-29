"""Stress joint jobs with repeated public pixels. No independent science claim."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import shutil
import tempfile

import field_stack
import joint_sequence
import star_ui
from sutherland_ui import build,sha256


@contextmanager
def repetitions(observations,base,repeats):
    assert repeats>=1
    root=observations.resolve(strict=True)
    sources=[root/key/'input.fit' for key in
             ('ibcj01ttq','ibcj04jdq','ibcj01u9q','ibcj04jtq','ibcj07e0q','ibcj07elq')]
    hashes=list(map(sha256,sources))
    files=[]
    for i,p in enumerate(sources*repeats):
        f=base/f'light-{i:04d}.fit'
        if i<len(sources):
            shutil.copyfile(p,f)
            f.chmod(0o400)
        else:
            f.hardlink_to(files[i%len(sources)])
        files.append(f)
    try:
        yield files
    finally:
        assert list(map(sha256,files))==hashes*repeats
        assert list(map(sha256,sources))==hashes


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for name in ('cli','observations','out'):
        arg.add_argument(name,type=Path)
    arg.add_argument('--repeat',type=int,default=10)
    arg.add_argument('--default',action='store_true',help='Use 1170 × 800 instead of compact')
    arg.add_argument('--cli-only',action='store_true')
    arg.add_argument('--method',choices=('mean','weighted','median','sigma','rejection','trim','max'),default='mean')
    a=arg.parse_args()
    cli=a.cli.resolve(strict=True)
    a.out.mkdir()
    with tempfile.TemporaryDirectory() as work, repetitions(a.observations,Path(work),a.repeat) as files:
        base=Path(work)
        summary=joint_sequence.report(cli,'joint-field',files)
        assert len(summary)==len(files)
        print('Repeated exposures',len(files),summary[1]['model'],
              sum(int(r['matched']) for r in summary[1:]),'directional matches',flush=True)
        for group in ([files[:6],files] if a.repeat>1 else [files]):
            master=a.out/f'master-{len(group)}.fit'
            sec,rss=field_stack.run(cli,'stack',a.method,master,'--joint-field',*group)
            print(a.method,len(group),'s',sec,'RSS',rss,flush=True)
        if not a.cli_only:
            app=base/'app'
            build(app,Path(__file__).resolve().parents[1],template='star_ui.blood.in')
            star_ui.run_trial(app/'trial',a.out/'ui',files,'joint-field',a.method,not a.default,sha256(master))


if __name__=='__main__':
    main()
