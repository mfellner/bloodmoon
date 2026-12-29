"""Tie the preregistered visits to the tested CLI, modules and numerical recipes."""
import argparse
import json
from pathlib import Path

from astropy.io import fits
import numpy as np

from apophis_means import ulps
from tarantula import sha, write, selection, PLAN, DIGEST
from tarantula_diffusion import diffuse


BASE = PLAN.parent
LOCK = BASE/'tarantula-lock.json'
TESTS = Path(__file__).resolve().parent


def versions(cli):
    files = sorted(TESTS.glob('tarantula*.py'))+[TESTS/'tarantula_wasm.mjs']
    files += [TESTS/(s+'.py') for s in ('apophis_means','dslr_quality','flip_quality','tucanae')]
    return dict(plan=DIGEST,cli=sha(cli),modules={k:sha(TESTS.parent/'build'/k/'engine.wasm')
                                              for k in ('web','site')},
                tests={p.name:sha(p) for p in files})


def validate(root,split,cli):
    data = json.loads((root/'report.json').read_bytes())
    assert data['split']==split and data['plan']==DIGEST and data['cli']==sha(cli)
    rows = []
    for expected,record in zip(selection(split),data['images'],strict=True):
        assert record['id']==expected['id']
        source = root/record['id']
        assert all(record['checks'].values()) and len(record['checks'])==6
        sample = record['paired']['all']
        assert len(record['paired']['positions'])==sample['n']==64 and sample['missing_width']==0
        assert abs(sample['linear_bias']['estimate'])<=.01 and abs(sample['width_ratio']['estimate']-1.)<=.02
        assert record['sky']['low']['all']['denoise']<record['sky']['low']['all']['input']
        assert record['psf']['failed']==0 and record['psf']['rank']==3 and record['noise']['agrees']
        for kind in ('original','added'):
            folder = source/kind
            item = record[kind]
            assert item['worst']<=2 and item['outside']==0
            assert len(item['refusals'])==3 and item['samples']==1014*1014
            assert not (folder/'unsafe.fit').exists()
            for stem,digest in item['sha256'].items():
                assert sha(folder/(stem+'.fit'))==digest
            raw = fits.getdata(folder/'input.fit').astype('f4')
            errors = ulps(fits.getdata(folder/'denoise.fit'),diffuse(raw,.5))
            assert errors.max()<=1
            rows.append(dict(id=record['id'],kind=kind,samples=int(errors.size),
                             differing=int(np.count_nonzero(errors)),worst=int(errors.max())))
    return rows


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('stage',choices=['freeze','check','audit'])
    for k in ('cli','cache','out'):
        arg.add_argument(k,type=Path)
    a=arg.parse_args()
    lock = versions(a.cli)
    if a.stage=='freeze':
        assert not LOCK.exists()
        assert not any((a.cache/(v['id']+'_flt.fits')).exists() for v in selection('validation'))
        lock['development'] = sha(a.out/'report.json')
        lock['controls'] = validate(a.out,'development',a.cli)
        write(LOCK,lock)
    else:
        expected = json.loads(LOCK.read_bytes())
        assert all(expected[k]==v for k,v in lock.items())
        if a.stage=='audit':
            receipt = validate(a.out,'validation',a.cli)
            write(a.out/'oracle.json',receipt)
            print(receipt)
    print('Locked instruments and scripts',sha(LOCK))
