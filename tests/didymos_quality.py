"""Audit signed pixels and target quality independently of the paired timing runs."""
import csv
import json

from astropy.io import fits
import numpy as np

from apophis_bench import assessment, sequence
from apophis_means import reference
from apophis_motion import truth
import apophis_quality as quality
from didymos_trial import offsets
from dslr import sha
from flip_siril import write


def shifts_for(root, engine, row, motion):
    if engine == 'blood':
        folder = root.parent/'reports'
        shifts = offsets(folder,motion)
        with (folder/'track-utc_refined.csv').open() as f:
            points = np.array([[float(r[k]) for k in ('measured_x_px','measured_y_px')]
                               for r in csv.DictReader(f)])
        np.testing.assert_allclose(points-points[0],shifts,rtol=0,atol=2e-8)
    else:
        points = np.array(row['psf'])
        text = (root/'warm/siril/light_.seq').read_text()
        expected = sequence(points-points[0]).replace("S 'move_'", "S 'light_'")
        # Siril may add state to the seq file during stacking. Check the
        # actual linear registration components that were handed to it.
        def parsed(seq):
            shifts = []
            for line in seq.splitlines():
                if not line.startswith('R0 '):
                    continue
                values = line.split()
                matrix = np.array(values[values.index('H')+1:],dtype=float).reshape((3,3))
                np.testing.assert_array_equal(matrix[:,:2],np.eye(3)[:,:2])
                assert matrix[2,2]==1
                shifts.append([-matrix[0,2],matrix[1,2]])
            return np.array(shifts)
        shifts = parsed(expected)
        np.testing.assert_allclose(shifts,points-points[0],rtol=0,atol=1.e-9)
        np.testing.assert_allclose(parsed(text),shifts,rtol=0,atol=1.e-6)
    assert np.isfinite(shifts).all() and len(shifts) == len(motion['ids'])
    return points, shifts


def score(root, engine, files, motion, positions, ideal):
    tracked = root.name=='tracked'
    repeat = json.loads((root/'paired.json').read_bytes())[engine]
    folder = root/'warm'/engine
    job = json.loads((folder/'result.json').read_bytes())
    assert job == repeat['warm']
    ok = repeat['completed']==5 and repeat['distinct_pixels']==1 and job['produced']
    result = dict(repeatable=ok, produced=job['produced'], assisted=job['assisted'])
    if not job['produced']:
        result.update(failure=job['failure'], checks=assessment(result, tracked))
        return result
    assert sha(folder/'average.fit') == job['sha256']
    image, h = fits.getdata(folder/'average.fit',header=True)
    assert h['BITPIX']==-32 and np.isfinite(image).all()
    assert image.shape==fits.getdata(files[0]).shape
    item = dict(unit='SCI', comparable=True, received_zero=int((image==0).sum()),
                received_one=int((image==1).sum()))
    result.update(score=item, celestial_wcs=job['celestial_wcs'])
    shifts = np.zeros((len(files),2))
    factor = 1.
    if tracked:
        xy, shifts = shifts_for(root,engine,job,motion)
        if positions is not None:
            track = quality.position_errors(xy,positions)
            track['passed'] &= not motion['reference_failures']
            item['track'] = track
        if engine=='siril':
            if job['normalizations'] != len(files):
                item.update(comparable=False,unit='unknown')
                result.update(checks=assessment(result, tracked))
                return result
            factor = 65535.
    sampling = quality.signed_mean(files,shifts,image,scale=factor)
    item['sampling'] = sampling
    if engine=='siril' and not tracked:
        # Diagnostic only, including exact agreement on near-zero data.
        # Never assign physical units or fit a scale to a plain Siril mean.
        item.update(unit='as_written',comparable=not sampling['over_one'])
        sampling['scale_assumed'] = 1.
    else:
        item['scale_to_adu'] = factor
    if tracked and positions is not None:
        measured = quality.profile(image.astype(float)*factor,positions[0])
        item.update(profile=measured,relative=quality.relative(measured,ideal))
        if 'refused' in measured:
            item['comparable'] = False
    result.update(checks=assessment(result,tracked))
    return result


def compare(files, frames, positions, folder):
    motion = json.loads((folder/'reports/motion.json').read_bytes())
    assert motion['ids'] == [f['id'] for f in frames]
    rejected = [v for v in positions['failures'] if v[0] in motion['ids']]
    assert motion['reference_failures'] == rejected
    measured = all(isinstance(f['target'],dict) for f in frames)
    row = dict(ids=motion['ids'],identity_failures=rejected,measured=measured,cases={})
    xy, ideal = None, None
    if measured:
        xy, _ = truth(frames)
        image, _ = reference(files,xy-xy[0])
        ideal = quality.profile(image,xy[0])
        row.update(ideal=ideal,unstacked=quality.unstacked(files,xy),
                   displacement=float(np.linalg.norm(xy[-1]-xy[0])))
        del image
    for name in ('unaligned','tracked'):
        if name=='tracked' and 'blocked' in motion:
            row['cases'][name] = dict(blocked=motion['blocked'])
            continue
        tests = {}
        for engine in ('blood','siril'):
            tests[engine] = score(folder/name,engine,files,motion,xy,ideal)
            print(folder.name,name,engine,tests[engine]['checks'],flush=True)
        row['cases'][name] = tests
    write(folder/'quality.json',row)
    return row
