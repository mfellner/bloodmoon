"""Audit signed primary FITS ingestion, collision and reopen on the locked PDS band."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from astropy.io import fits

from didymos_files import digest, filename, plan, sources, validate


def inspect(cli,source,record,folder,controls):
    def run(*cmd,exit_code=0):
        job=subprocess.run([cli,*cmd],cwd=folder,timeout=180,capture_output=True)
        assert job.returncode==exit_code, (record['number'],cmd[0],job.returncode)
    assert digest(source)==record['sha256']
    out=folder/'detector.fits'
    back=folder/'reopened.fits'
    run('info',source)
    run('process',source,out)
    result=digest(out)
    with fits.open(source,memmap=True) as a, fits.open(out,memmap=True) as b:
        h,oh=a[0].header,b[0].header
        assert oh['BITPIX']==-32 and oh['NAXIS']==2 and len(b)==1
        assert 'CHECKSUM' not in oh and 'DATASUM' not in oh
        omitted={'SIMPLE','BITPIX','NAXIS','NAXIS1','NAXIS2','EXTEND','CHECKSUM',
                 'DATASUM','BZERO','BSCALE','BLANK','DATAMIN','DATAMAX'}
        def retained(header):
            return [card.image for card in header.cards if card.keyword not in omitted]
        assert retained(h)==retained(oh)
        raw,got=a[0].data,b[0].data
        assert raw.shape==got.shape==(4096,4096)
        assert np.array_equal(raw.view('>u4'),got.view('>u4'))
        assert (got<0).sum()==record['negative']
        if controls:
            with source.open('rb') as f, (folder/'cut.fit').open('xb') as tmp:
                tmp.write(f.read(a[0].fileinfo()['datLoc']+raw.nbytes-1))
            run('process','cut.fit','absent.fit',exit_code=1)
            assert not (folder/'absent.fit').exists()
    if controls:
        run('process',source,out,exit_code=1)
        assert digest(out)==result
    run('info',out)
    run('process',out,back)
    assert digest(back)==result and digest(source)==record['sha256']
    return dict(number=record['number'],source=record['sha256'],output=result,samples=raw.size,
                negative=record['negative'],controls=controls)


def check(cli,cache,band,receipt,first):
    rows=json.loads(receipt.read_bytes())
    if first:
        assert band=='w' and len(rows)==1 and rows[0]['number']==146
        paths=[cache/'w'/filename(146)]
        assert validate(paths[0],plan(band)[0],json.loads((cache/'raw-146.json').read_bytes()))==rows[0]
    else:
        paths=sources(cache,band,receipt)
    result=[]
    for i,(path,row) in enumerate(zip(paths,rows,strict=True)):
        with tempfile.TemporaryDirectory() as work:
            item=inspect(cli,path,row,Path(work).resolve(),i==0)
            print(item['number'],item['output'],flush=True)
            result.append(item)
    return dict(band=band,cli=digest(cli),samples=sum(r['samples'] for r in result),
                negative=sum(r['negative'] for r in result),frames=result)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('cache',type=Path)
    arg.add_argument('band',choices=['w','rp'])
    arg.add_argument('receipt',type=Path)
    arg.add_argument('output',type=Path)
    arg.add_argument('--first',action='store_true')
    a=arg.parse_args()
    result=check(a.cli.resolve(),a.cache.resolve(),a.band,a.receipt,a.first)
    print(result['samples'],result['negative'])
    with a.output.open('x') as out:
        json.dump(result,out,indent=2)
        out.write('\n')
