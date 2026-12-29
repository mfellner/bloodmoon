"""Evaluate the preselected synthetic-screen survivor on the known M31 detector inputs."""
import argparse
import hashlib
import json
from pathlib import Path

from astropy.io import fits
import numpy as np
from scipy import ndimage

from dslr import sha
import dslr_night as night
import dslr_quality as quality
from dslr_registration import detector, read_report
from flip_siril import write
from registered_color import compare, recover

ROOT = Path(__file__).resolve().parents[1]


def read(p):
    return json.loads(p.read_bytes())


def original(cli, siril, raw, biases, lab):
    sources = night.sample(raw,biases)
    manifest = read(ROOT/'tracking/m31-inputs.json')
    assert read(lab/'inputs.json')==manifest
    assert read(lab/'setup.json')==dict(cli=sha(cli),siril=sha(siril),incompatible=[])
    night.checked(sources,manifest)
    assert sha(lab/'rotation/registration.csv') == sha(lab/'geometry/registration.csv')
    for engine in ('blood','siril'):
        p = lab/'pairs/warm'/engine
        assert sha(p/'average.fit')==read(p/'result.json')['sha256']
    return sources


def prepare(cli, siril, raw, biases, lab, root):
    root.mkdir()
    sources = original(cli,siril,raw,biases,lab)
    groups,report = night.prepare(cli,root,sources)
    assert sha(report)==sha(lab/'geometry/registration.csv')
    assert sha(root/'quality.csv')==sha(lab/'rotation/quality.csv')
    night.checked(sources,read(ROOT/'tracking/m31-inputs.json'))
    rows = {k:[dict(file=str(p.relative_to(root)),sha256=sha(p)) for p in v] for k,v in groups.items()}
    for p in night.paths(groups):
        p.chmod(0o400)
    write(root/'receipt.json',rows)


def checked(root):
    groups = {}
    for key,rows in read(root/'receipt.json').items():
        groups[key] = []
        for item in rows:
            path = root/item['file']
            assert path.parent==root/'trim' and not path.is_symlink() and not path.stat().st_mode & 0o222
            assert sha(path)==item['sha256']
            groups[key].append(path)
    assert len(groups['light'])==44 and len(night.paths(groups))==82
    return groups


def reconstruct(groups, transforms):
    dark, divisor = detector(groups)
    total = np.zeros((3,3744,5616),dtype='f8')
    count = np.zeros(total.shape[1:],dtype='u2')
    for i, (path, (a,b,x,y)) in enumerate(zip(groups['light'],transforms,strict=True)):
        raw, head = fits.getdata(path,header=True)
        assert head['BAYERPAT']=='GBRG' and head['ROWORDER']=='TOP-DOWN'
        light = (raw.astype('f4')-dark)/divisor
        for c, channel in enumerate(recover(light)):
            if i:
                channel = ndimage.affine_transform(channel, [[a,b],[-b,a]], [y,x],
                                                   order=1, mode='constant', cval=np.nan,
                                                   prefilter=False)
            good = np.isfinite(channel)
            if not c:
                count += good
            np.add(total[c],channel,where=good,out=total[c])
        print('Reconstructed light',i+1,flush=True)
    assert count.min()==1 and count.max()==len(transforms)
    return (total/count).astype('f4')


def metrics(z, points, blank, truth):
    report,stars,width,sky = quality.evaluate(z,points,blank,truth)
    return report,np.column_stack((stars[:,1],width)),sky


def compare_field(cli,siril,raw,biases,lab,root):
    sources = original(cli,siril,raw,biases,lab)
    study = lab/'rotation'
    groups = checked(root)
    assert night.tiles(root/'trim',night.accepted(sources))==groups
    assert sha(root/'registration.csv')==sha(study/'registration.csv')
    transforms = read_report(root/'registration.csv',44)
    points,truth,blank,scales = quality.independent(groups,study)
    previous = read(study/'quality.json')
    assert np.array_equal(np.loadtxt(study/'blood-apertures.csv',delimiter=',',skiprows=1)[:,:5],
                          np.column_stack((points,truth)))
    assert previous['reference']==scales
    prior = {}
    for name in ('blood','siril'):
        scale = 1. if name=='blood' else 65535.*scales['whole']/scales['center']
        image = quality.load(lab/'pairs/warm'/name/'average.fit').astype('f8')*scale
        old = metrics(image,points,blank,truth)
        assert dict(old[0],scale=scale)==previous[name]
        prior[name] = old
        del image
    assert compare(prior['blood'],prior['siril'])['paired']==previous['paired_95']
    print('Reproduced original stars, fluxes, widths, blank apertures and intervals',flush=True)
    candidate = reconstruct(groups,transforms)
    result = compare(metrics(candidate.astype('f8'),points,blank,truth),prior['siril'])
    result.update(script=sha(Path(__file__)),kernel=sha(ROOT/'tests/registered_color.py'),
                  transforms=sha(root/'registration.csv'),stars=sha(study/'blood-apertures.csv'),
                  positions=sha(study/'positions.csv'),previous=sha(study/'quality.json'),
                  pixels=hashlib.sha256(candidate.astype('<f4').tobytes()).hexdigest(),
                  negative=int(np.count_nonzero(candidate<0)))
    assert checked(root)==groups
    night.checked(sources,read(ROOT/'tracking/m31-inputs.json'))
    write(root/'measurement.json',result)
    print(result['checks'],result['paired'],result['measured']['flux_bias'],flush=True)
    assert all(result['checks'].values()), 'Stop at the known-pixel comparison'


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('stage',choices=['prepare','compare'])
    keys = ('cli','siril','raw','biases','lab','root')
    for key in keys:
        arg.add_argument(key,type=Path)
    a = arg.parse_args()
    action = prepare if a.stage=='prepare' else compare_field
    action(*(getattr(a,k).resolve() for k in keys))
