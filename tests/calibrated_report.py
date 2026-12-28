"""Process-level report checks using only the Python standard library."""
from pathlib import Path
import csv
import io
import struct
import subprocess
import sys
import tempfile


def image(points, date):
    cards={'SIMPLE':'T','BITPIX':-32,'NAXIS':2,'NAXIS1':128,'NAXIS2':96,
           'DATE-OBS':"'"+date+"'","OBJECT":"'test'","INSTRUME":"'camera'",
           "FILTER":"'V'","GAIN":1,"XBINNING":1,"YBINNING":1,"EXPTIME":60,"SET-TEMP":-10}
    header=''.join((k.ljust(8)+'= '+str(v).rjust(20)).ljust(80) for k,v in cards.items())
    data=bytearray(128*96*4)
    for i,value in points.items():
        struct.pack_into('>f',data,i*4,value)
    return (header+'END').ljust(2880).encode()+data.ljust(2880*((len(data)+2879)//2880),b'\0')


def test(cli,root):
    def run(*options,ok=True):
        p=subprocess.run([cli,'registration','shift',*options],cwd=root,capture_output=True,timeout=10)
        assert not ok or p.returncode==0,(options,p.stderr)
        if not ok:
            assert p.returncode and not p.stdout,(options,p.returncode,p.stdout[:150])
            return
        return list(csv.DictReader(io.StringIO(p.stdout.decode())))

    pattern={i:1600 for i in [1413,2532,3136,4852,6700,6971,8501,9732]}
    stars=[2323,4037,4872,9011]
    a,b='2026-03-20T23:59:30','2026-03-21T00:00:30'
    files={'dark.fit':image(pattern,a),
           'ref.fit':image({**pattern,**{p:56 for p in stars}},a),
           'light.fit':image({**pattern,**{p+2:72 for p in stars}},b)}
    files['light.data']=files['light.fit']
    for name,payload in files.items():
        (root/name).write_bytes(payload)
    night='--masters=median:median:median:night'
    paths=['dark.fit','ref.fit','light.fit']
    good=run('--roles=DLL',night,*paths)
    assert len(good)==2 and good[0]['status']=='reference' and good[1]['status']=='matched'
    assert float(good[1]['dx_px'])==2 and float(good[1]['rms_px'])==0 and good[1]['matched']=='4'
    assert good!=run(*paths[1:])
    assert good==run('--roles=LDL','ref.fit','dark.fit','light.data')
    assert float(run('--roles=LLD',*reversed(paths))[1]['dx_px'])==-2
    for bad in ['--roles=LL','--roles=DDL','--roles=DLLL','--roles=DKL',
                '--roles=LLL','--roles=','--roles=DL☾']:
        run(bad,*paths,ok=False)
    for method in ('mean:mad:mean','median:mean','median:median:mean:date','median:mean:bad'):
        run('--roles=DLL','--masters='+method,*paths,ok=False)
    run('--roles=DLL',night,*paths[:2],'missing.fit',ok=False)
    run('--roles=DLL','--masters=',ok=False)
    assert {p.name:p.read_bytes() for p in root.iterdir()}==files
    print('Calibrated report matched disk and memory, reversed the reference and refused invalid input')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as work:
        test(Path(sys.argv[1]).resolve(),Path(work))
