"""Resume a pre-existing, interrupted deep Joint stars stack on a later build."""
import argparse
from pathlib import Path
import tempfile

import field_stack
from joint_scale import repetitions
from sutherland_ui import sha256


def recovery(old,new,base,folder,mode,repeats):
    with repetitions(base,folder,repeats) as files:
        cp=folder/'night.bmresume'
        result=folder/'first.fit'
        args=['resume',mode,cp,result,'--joint-field',*files]
        field_stack.run(old,*args)
        tiles=sorted(folder.glob(cp.name+'.tile.*'),key=lambda p:int(p.suffix[1:]))
        assert len(tiles)>=4
        expected=sha256(result)
        finished={p:sha256(p) for p in [cp,*tiles]}
        # A complete prior job must still be readable without rewriting it.
        args[3]=folder/'all.fit'
        field_stack.run(new,*args)
        assert sha256(args[3])==expected
        assert all(sha256(p)==value for p,value in finished.items())
        # Preserve the last two tiles outside of the checkpoint. The job
        # must regenerate them, with neither a gap nor a duplicate light.
        for p in tiles[-2:]:p.rename(p.with_suffix(p.suffix+'.withheld'))
        args[3]=folder/'recovered.fit'
        args[5],args[6]=args[6],args[5]
        field_stack.run(new,*args,ok=False)
        assert not args[3].exists() and all(not p.exists() for p in tiles[-2:])
        args[5],args[6]=args[6],args[5]
        time,rss=field_stack.run(new,*args)
        assert sha256(args[3])==expected
        assert all(sha256(p)==value for p,value in finished.items())
        field_stack.run(new,*args,ok=False)
        assert sha256(args[3])==expected
        direct=folder/'direct.fit'
        field_stack.run(new,'stack',mode,direct,'--joint-field',*files)
        assert sha256(direct)==expected
        print(mode,len(files),'lights',len(tiles),'tiles, resume',time,'s',rss,'peak bytes',
              sum(p.stat().st_size for p in finished),'checkpoint bytes',expected,flush=True)


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for key in ('baseline','cli','observations'):
        arg.add_argument(key,type=Path)
    arg.add_argument('--repeat',type=int,default=10)
    arg.add_argument('--methods',nargs='+',default=['mean','weighted'],
                     choices=['mean','weighted','median','sigma','trim','rejection','max'])
    a=arg.parse_args()
    for mode in a.methods:
        with tempfile.TemporaryDirectory() as work:
            recovery(a.baseline.resolve(),a.cli.resolve(),a.observations,Path(work),mode,a.repeat)


if __name__=='__main__':
    main()
