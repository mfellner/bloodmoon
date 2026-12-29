"""Render and exercise the Mac alignment inspector on public development pixels."""
import argparse
import math
from pathlib import Path
import subprocess
import tempfile

from sutherland_ui import build, sha256


def run_trial(exe,folder,paths,method,mode,compact,expected=None):
    folder.mkdir()
    args=[exe,method,mode,*paths,'--headless-render','view.png','--frames','8192',
          '--compact' if compact else '--default']
    trial=subprocess.run(args,cwd=folder,timeout=90,capture_output=True,text=True)
    (folder/'trial.log').write_text(trial.stdout+'\n'+trial.stderr)
    print(method,folder.name,flush=True)
    if trial.returncode:
        print(trial.stdout[-300:],trial.stderr[-300:])
        trial.check_returncode()
    assert (folder/'view.png').is_file()
    if mode in ('setup','overlay'):
        if method=='joint-field' and mode=='overlay':assert 'Pair' in trial.stdout
        print(trial.stdout.strip())
        return
    times={}
    for line in trial.stdout.splitlines():
        label,_,ns=line.rpartition(',')
        if not ns.isdigit():
            continue
        label=label.split(' · ')[0].split(' light ')[0].split(' frame ')[0]
        times.setdefault(label,[]).append(int(ns)/1e6)
    assert len(times['Total'])==1
    detect=['Finding stars','Matching stars','Fitting field distortion',
            'Refining camera distortion','Checking camera fit'] if method=='joint-field' else ['Registering']
    if mode=='weighted':detect[0]='Measuring and registering'
    for phase in detect+['Combining pixels']:
        assert len(times['Cancel '+phase])==1
    for label,values in times.items():
        p95=sorted(values)[math.ceil(.95*len(values))-1]
        print(label,len(values),round(p95,2),round(max(values),2))
        if label!='Total':
            assert max(values)<=500 if label.startswith('Cancel ') else p95<=100
    assert sha256(folder/'result.fit')==expected


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('cli','observations','out'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--before',action='store_true')
    parser.add_argument('--joint',action='store_true')
    parser.add_argument('--source',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--dark',type=Path,help='Synthetic dark from field_stack.py development')
    args=parser.parse_args()
    directory=args.out.resolve()
    directory.mkdir()
    root=args.observations.resolve()
    with tempfile.TemporaryDirectory() as working:
        app=Path(working)/'app'
        build(app,args.source,template='star_ui.blood.in')
        for label in (['joint'] if args.joint else ['solved','star']):
            name='solved.fit' if label=='solved' else 'input.fit'
            files=[root/key/name for key in ('ibcj01ttq','ibcj04jdq')]
            if args.joint:
                files+=[root/key/name for key in ('ibcj01u9q','ibcj04jtq','ibcj07e0q','ibcj07elq')]
            original=[sha256(p) for p in files]
            method='field' if label=='solved' or args.before else 'star-field'
            if args.joint:method='star-field' if args.before else 'joint-field'
            tests=['setup','overlay']
            expected=None
            if not args.before:
                tests.append('run')
                master=directory/(label+'.fit')
                subprocess.run([args.cli.resolve(),'stack','mean',master,'--'+method,*files],check=True)
                expected=sha256(master)
            for compact in (True,False):
                for mode in tests:
                    folder=directory/f'{label}-{mode}-{760 if compact else 1170}'
                    run_trial(app/'trial',folder,files,method,mode,compact,expected)
            if label in ('star','joint') and args.dark and not args.before:
                dark=args.dark.resolve()
                prior=sha256(dark)
                calibrated=directory/'corrected.fit'
                subprocess.run([args.cli.resolve(),'calibrate','L'*len(files)+'D','mean',calibrated,'--'+method,*files,dark],check=True)
                assert sha256(calibrated)!=expected
                for compact in (True,False):
                    run_trial(app/'trial',directory/f'dark-{760 if compact else 1170}',files+[dark],
                              method,'dark',compact,sha256(calibrated))
                assert sha256(dark)==prior
            assert original==[sha256(p) for p in files]


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
