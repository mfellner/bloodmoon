"""Audit one full-frame Cerro Tololo night without touching the camera originals."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from astropy.io import fits
import numpy as np

from lco import measure, obtain, sha256, source
from sutherland import ROLE, command, restart
from sutherland_ui import build, host

ROOT=Path(__file__).resolve().parents[1]/'tracking'
PLAN=ROOT/'m83-plan.json'
LOCK='a8413d1d17283085f1bd335accd9275455242f3877cc6d7f49e74f975ae92eaf'
BANDS=('B','V','rp','H-Alpha')
FULL=(6422,9600)
ACTIVE=(6388,9576)
# All four development master flats have non-positive samples in
# columns 0..23 of TRIMSEC and nowhere else. Freeze one rectangle.
LEFT=24
SCIENCE=(6388,9552)
SMALL=94857511
LATE=94875837


def read_plan(split):
    assert sha256(PLAN)==LOCK
    plan=json.loads(PLAN.read_text())
    window_file=ROOT/'m83-windows.json'
    assert sha256(window_file)=='be130a4eb162f6935d119a6dd416f336d1d8d9be8645f3a9e7fab1ec52ca3aba'
    windows=json.loads(window_file.read_text())
    assert len(set(windows))==len(windows)==75
    assert len(plan)==len(set(r[0] for r in plan))==226
    assert set(windows).issubset({r[0] for r in plan if r[5]!='validation'})
    by_role=defaultdict(list)
    exclusions=Counter()
    for row in plan:
        key,stamp,kind,seconds,band,label,md5=row
        when=datetime.fromisoformat(stamp)
        assert when.tzinfo==timezone.utc
        if key in windows:
            exclusions['window']+=1
        elif (when-timedelta(hours=12)).date().isoformat()!='2026-05-23':
            exclusions['other night']+=1
        elif kind=='EXPOSE':
            assert label in ('development','validation') and band in BANDS
            assert seconds==(600 if band=='H-Alpha' else 300)
            if label==split or split=='combined':
                by_role['L',band].append(row)
        elif kind=='SKYFLAT' and band in BANDS:
            by_role['F',band].append(row)
        elif kind in ('BIAS','DARK'):
            assert seconds==(0 if kind=='BIAS' else 300)
            by_role[ROLE[kind],None].append(row)
        else:
            assert kind=='SKYFLAT'
            exclusions['other filter']+=1
    assert exclusions=={'window':75,'other night':20,'other filter':20}
    assert len(by_role['B',None])==15 and len(by_role['D',None])==5
    for band in BANDS:
        assert len(by_role['F',band])==5
        sides=Counter(r[1][8:10] for r in by_role['L',band])
        dev=Counter({'23':2,'24':7})
        valid=Counter({'23':1,'24':7 if band=='H-Alpha' else 8})
        assert sides==dict(development=dev,validation=valid,combined=dev+valid)[split]
    controls=[next(row for row in plan if row[0]==k) for k in (SMALL,LATE)]
    assert SMALL in windows and LATE not in windows
    assert all(r[2]=='DARK' and r[3]==300 and r[5]=='master candidate' for r in controls)
    return by_role,controls


def check_header(path,row):
    i,stamp,kind,seconds,band,_,_=row
    h=fits.getheader(path,1)
    actual=datetime.fromisoformat(h['DATE-OBS'])
    if actual.tzinfo is None:actual=actual.replace(tzinfo=timezone.utc)
    assert actual==datetime.fromisoformat(stamp)
    assert ((actual-timedelta(hours=12)).date().isoformat()=='2026-05-23')==(i!=LATE)
    assert (h['OBSTYPE'],h['EXPTIME'],h['FILTER'])==(kind,seconds,band)
    if kind=='EXPOSE':assert h['OBJECT']=='M83'
    assert (h['INSTRUME'],h['GAIN'],h['CCDSTEMP'],h['CCDSUM'])==('sq43',.77,5.,'1 1')
    assert h['BITPIX']==16 and h['SATURATE']==60000 and h['NSUBREAD']==1 and not h['SUBREAD']
    assert (h['CCDSEC'],h['DETSEC'])==('[1:9600,1:6422]','UNKNOWN')
    grid=(h['CONFMODE'],h['NAXIS2'],h['NAXIS1'],h['TRIMSEC'])
    if i==SMALL:assert grid==('central30x30',2400,2400,'[1:2400,1:2400]')
    else:assert grid==('full_frame',*FULL,'[1:9576,35:6422]')


def group(rows,band):
    return [*rows['L',band],*rows['B',None],*rows['D',None],*rows['F',band]]


def inventory(cache,rows,fetch):
    known={}
    for filename,count,digest in [
        ('m83-files.json',78,'fe66bcb50ca3a0eb6aa333e09bb719399b0ea5a4d86c64022b160597c1744c5f'),
        ('m83-reserved.json',35,'866043e58796636bd5ba7deb07669186fd5aa6681316362f1aab8db0e2ab1ef5'),
    ]:
        index=ROOT/filename
        assert sha256(index)==digest
        entries=json.loads(index.read_text())
        assert len(entries)==count
        for key,name,size,sha in entries:
            assert key not in known
            known[key]=dict(id=key,filename=name,size=size,sha256=sha)
    assert len({i['filename'] for i in known.values()})==113
    paths={}
    hashes={}
    for row in rows:
        key=row[0]
        if key in paths:continue
        assert key in known
        if fetch:
            if shutil.disk_usage(cache).free<9*1024**3:raise RuntimeError('Insufficient free space')
            obtain(cache,known[key])
        p=source(cache,dict(id=key))
        assert not p.is_symlink() and p.is_file(),key
        with p.open('rb') as f:
            assert hashlib.file_digest(f,'md5').hexdigest()==row[-1],key
        hashes[p]=sha256(p)
        assert p.stat().st_size==known[key]['size'] and hashes[p]==known[key]['sha256'],key
        check_header(p,row)
        paths[key]=p
    print('Input files',len(paths),'bytes',sum(p.stat().st_size for p in paths.values()),flush=True)
    return paths,hashes


def controls(cli,groups,paths,root):
    def attempt(label,selection,roles,reason):
        args=command([paths[r[0]] for r in selection],roles,'bad.fit')
        measure(cli,root,label,args,expected=1)
        assert reason in (root/(label+'.log')).read_text(),label
        assert not (root/'bad.fit').exists()
    def first(role,band=None):return groups[role,band][0]
    with tempfile.TemporaryDirectory(dir=root) as work:
        for i in (SMALL,LATE):
            n=exact(cli,paths[i],Path(work)/f'{i}.fit',False)
            print('Detector control',i,'exact samples',n,flush=True)
    lights=groups['L','B'][:2]
    bias=first('B')
    dark=first('D')
    flat=first('F','B')
    for key,label,reason in [(SMALL,'wrong-grid','dimensions'),(LATE,'wrong-night','Input')]:
        attempt(label,[*lights,bias,[key],flat],'LLBDF',reason)
    attempt('wrong-filter',[*lights,bias,dark,first('F','V')],'LLBDF','Input')
    attempt('missing-group',[*lights,first('L','V'),bias,dark,flat],'LLLBDF','Input')
    attempt('wrong-exposure',[*groups['L','H-Alpha'][:2],bias,dark,first('F','H-Alpha')],
            'LLBDF','Input')
    split=[lights[0],groups['L','B'][-1],bias,dark,flat]
    args=command([paths[r[0]] for r in split],'LLBDF','bad.fit')
    args[4]=args[4].replace(':night',':date')
    measure(cli,root,'split-midnight',args,expected=1)
    assert 'Input' in (root/'split-midnight.log').read_text() and not (root/'bad.fit').exists()


def inspect_grid(groups,paths,root):
    """Derive the common usable rectangle from the masters alone."""
    if shutil.disk_usage(root).free<13*1024**3:
        raise RuntimeError('Insufficient work space')
    with tempfile.TemporaryDirectory(dir=root) as work:
        def median(rows):
            # One integer image in RAM at a time. Never modify a source.
            store=Path(work)/'samples'
            values=np.memmap(store,mode='w+',dtype='u2',shape=(len(rows),*ACTIVE))
            for i,row in enumerate(rows):
                image=fits.getdata(paths[row[0]])
                assert image.dtype==np.uint16 and image.shape==FULL
                values[i]=image[34:,:9576]
            out=np.empty(ACTIVE,dtype='i4')
            for y in range(0,len(out),48):
                s=slice(y,y+48)
                out[s]=np.median(values[:,s],axis=0,overwrite_input=True)
            del values
            store.unlink()
            return out
        bias=median(groups['B',None])
        for band in BANDS:
            raw=median(groups['F',band])
            flat=raw-bias
            y,x=np.nonzero(flat<=0)
            bounds=tuple(map(int,(x.min(),x.max(),y.min(),y.max())))
            good=flat[:,LEFT:]
            print('Detector',band,'invalid',len(x),'x y limits',bounds,'retained range',
                  int(good.min()),int(good.max()),'saturated median flat samples',
                  np.count_nonzero(raw[:,LEFT:]>=60000),flush=True)
            assert bounds==(0,LEFT-1,0,ACTIVE[0]-1)
            assert good.shape==SCIENCE and good.min()>0


def exact(cli,source_file,dest,trim,left=0):
    # The uncompressed file remains a temporary working copy, checked against
    # the archive pixels with a reader independent of the application.
    op='trimsec' if not left else f'trimsec={left},0,0,0'
    subprocess.run([cli,'process',source_file,dest,*([op] if trim else [])],
                   cwd=dest.parent,capture_output=True,check=True,timeout=240)
    raw,h=fits.getdata(source_file,header=True)
    data,out=fits.getdata(dest,header=True)
    expected=raw[34:6422,left:9576] if trim else raw
    grid=(2400,2400) if source_file.name==f'{SMALL}.fits.fz' else FULL
    assert raw.shape==grid and raw.dtype.kind in 'iu'
    assert data.shape==expected.shape and out['BITPIX']==-32
    for start in range(0,len(data),128):
        assert np.array_equal(data[start:start+128],expected[start:start+128])
    for key in ('DATE-OBS','GAIN','CCDSTEMP','CCDSUM','CONFMODE','OBSTYPE','INSTRUME',
                'SUBREAD','NSUBREAD','EXPTIME','SATURATE','MAXLIN','RDNOISE','DARKCURR','FILTER'):
        assert out[key]==h[key],(source_file.name,key)
    if trim:assert 'TRIMSEC' not in out and 'BIASSEC' not in out
    dest.chmod(0o400)
    return data.size


def reference(paths,roles,output):
    # Read small row groups so the reference has no need to hold a full
    # night's data in memory. All source copies were checked in exact().
    refs=defaultdict(list)
    for p,c in zip(paths,roles,strict=True):
        refs[c].append(fits.getdata(p,memmap=True))
    result=fits.getdata(output,memmap=True)
    assert result.dtype.kind=='f' and result.dtype.itemsize==4
    h,w=result.shape
    def chunks():
        for i in range(0,h,64):yield slice(i,min(i+64,h))
    def median(c,s):
        return np.median(np.stack([a[s] for a in refs[c]]),axis=0,
                         overwrite_input=True).astype('f4')
    normalization=0.
    for s in chunks():
        flat=median('F',s)-median('B',s)
        assert flat.min()>0.
        normalization+=flat.sum(dtype='f8')
    normalization/=h*w
    negatives=changed=saturated=0
    peak=0.
    error=0.
    for s in chunks():
        bias=median('B',s)
        thermal=median('D',s)-bias
        flat=((median('F',s)-bias).astype('f8')/normalization).astype('f4')
        total=np.zeros_like(bias,dtype='f8')
        for image in refs['L']:
            peak=max(peak,float(image[s].max()))
            saturated+=np.count_nonzero(image[s]>=60000)
            total+=((image[s].astype('f4')-bias)-thermal)/flat
        expected=(total/len(refs['L'])).astype('f4')
        part=result[s].astype('f4')
        assert np.isfinite(part).all()
        changed+=np.count_nonzero(part!=expected)
        error=max(error,float(np.max(np.abs(part-expected))))
        negatives+=np.count_nonzero(part<0)
        np.testing.assert_array_equal(part<0,expected<0)
        np.testing.assert_array_max_ulp(part,expected,maxulp=1)
    print('shape',result.shape,'peak',peak,'saturated',saturated,'negative',negatives,
          'different',changed,'worst ADU',error,flush=True)


def mac_checks(cli,app,work,used,roles,other,root,digest):
    # A same-grid flat from a different passband is deliberately last.
    control=work/'other-band.fit'
    exact(cli,other,control,True,LEFT)
    for compact in (True,False):
        label='compact' if compact else 'default'
        for mode in ('frames','quality','mean'):
            folder=root/(label+'-'+mode)
            host(app,[*used,control],roles+'F',len(used),folder,compact,mode,digest,m83=True)
            if mode=='mean':
                # The trial saved and reopened the file. host checked its hash.
                (folder/'result.fit').unlink()


def run_band(cli,group_rows,paths,root,interrupt,app,other):
    root.mkdir()
    original=[paths[r[0]] for r in group_rows]
    roles=''.join(ROLE[r[2]] for r in group_rows)
    assert roles=='L'*roles.count('L')+'B'*15+'D'*5+'F'*5
    reserve=9*1024**3+4*np.prod(FULL)*(len(original)+8)
    if shutil.disk_usage(root).free<reserve:raise RuntimeError('Insufficient work space')
    print(root.name,roles,'mix',Counter(r[1][:10] for r in group_rows if r[2]=='EXPOSE'),flush=True)
    def invalid(name,inputs):
        target=root/(name+'.fit')
        measure(cli,root,name,command(inputs,roles,target),expected=1)
        assert not target.exists() and 'non-positive flat' in (root/(name+'.log')).read_text()
    invalid('raw-grid',original)
    for trim,left,label in [(False,0,'full'),(True,0,'camera'),(True,LEFT,'science')]:
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            work=Path(tmp)
            used=[]
            pixels=0
            for i,path in enumerate(original):
                copy=work/f'source-{i:02}.fit'
                pixels+=exact(cli,path,copy,trim,left)
                if trim:used.append(copy)
                else:copy.unlink()
                if i%10==9:print('checked',i+1,flush=True)
            print(label,'exact integers',pixels,flush=True)
            if not trim:continue
            if not left:
                invalid('camera-grid',used)
                continue
            dst=work/'master.fit'
            before=list(map(sha256,used))
            measure(cli,root,'science-grid',command(used,roles,dst))
            assert fits.getdata(dst,memmap=True).shape==SCIENCE
            reference(used,roles,dst)
            digest=sha256(dst)
            measure(cli,work,'collision',command(used,roles,dst),expected=1)
            assert sha256(dst)==digest
            measure(cli,work,'reopen',['info',dst])
            measure(cli,work,'export',['process',dst,'export.fit'])
            np.testing.assert_array_equal(fits.getdata(dst,memmap=True),fits.getdata(work/'export.fit',memmap=True))
            if interrupt:restart(cli,used,roles,work)
            if app:mac_checks(cli,app,work,used,roles,other,root,digest)
            assert before==list(map(sha256,used))
            print('science master',digest,flush=True)
            for log in work.glob('*.log'):log.rename(root/log.name)
            dst.rename(root/dst.name)


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    for name in ('cli','raw','output'):
        arg.add_argument(name,type=Path)
    arg.add_argument('--split',choices=['development','validation','combined'],default='development')
    arg.add_argument('--band',choices=['B','V','rp','all','controls','grid'],default='all')
    arg.add_argument('--fetch',action='store_true')
    arg.add_argument('--mac',action='store_true',help='Also run both offscreen native sizes on each eligible band')
    arg.add_argument('--no-restart',action='store_true',help='Omit interruption tests for a development pilot')
    a=arg.parse_args()
    if a.no_restart and a.split!='development':arg.error('Validation requires interruption tests')
    cli=a.cli.resolve(strict=True)
    raw=a.raw.resolve()
    out=a.output.resolve()
    out.mkdir()
    if a.fetch:raw.mkdir(parents=True,exist_ok=True)
    groups,reject=read_plan(a.split)
    bands=BANDS[:3] if a.band=='all' else ([] if a.band in ('controls','grid') else [a.band])
    selected=[r for band in bands for r in group(groups,band)]
    if a.band=='grid':
        selected+=groups['B',None]+[r for b in BANDS for r in groups['F',b]]
    negative=a.band in ('controls','all')
    if negative:
        selected+=reject+groups['L','B'][:2]+groups['L','B'][-1:]+groups['L','H-Alpha'][:2]
        selected+=[groups['L','V'][0],groups['B',None][0],groups['D',None][0]]
        selected+=[groups['F',band][0] for band in ('B','V','H-Alpha')]
    if a.band=='all':
        selected+=groups['L','H-Alpha']+groups['F','H-Alpha']
    foreign={b:groups['F','V' if b=='B' else 'B'][0] for b in bands}
    if a.mac:selected+=foreign.values()
    paths,hashes=inventory(raw,selected,a.fetch)
    print('CLI',sha256(cli),a.split,a.band,flush=True)
    try:
        if a.band in ('grid','all'):inspect_grid(groups,paths,out)
        if negative:controls(cli,groups,paths,out)
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            app=None
            if a.mac and bands:
                build(Path(tmp)/'app')
                app=Path(tmp)/'app/trial'
            for band in bands:
                other=paths[foreign[band][0]] if app else None
                run_band(cli,group(groups,band),paths,out/band,not a.no_restart,app,other)
    finally:
        assert all(sha256(p)==h for p,h in hashes.items())


if __name__=='__main__':
    main()
