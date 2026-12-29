"""Score signed 2024 ON detector samples and positions, keeping failed trials."""
import json
from pathlib import Path
import tempfile

import numpy as np
from astropy.io import fits

import apophis_quality as quality
from apophis_bench import assessment
from apophis_means import reference
from apophis_motion import truth
from dslr import sha
from dslr_registration import master
from flip_siril import flat_scales, write
from mono_quality import compare
from sinistro_trial import offsets


def reference_images(group, root):
    bias = master(group['B'])
    flat = master(group['F'])-bias
    assert flat.min() > 0
    scales = flat_scales(flat)
    divisor = (flat.astype('f8')/scales['whole']).astype('f4')
    paths = []
    for i, p in enumerate(group['L'], 1):
        raw = fits.getdata(p)
        dest = root/f'corrected_{i:05}.fit'
        fits.writeto(dest, (raw.astype('f4')-bias)/divisor)
        paths.append(dest)
    return paths, scales


def product(folder):
    run = json.loads((folder/'result.json').read_bytes())
    if not run['produced']:
        return run, None
    assert sha(folder/'average.fit') == run['sha256']
    z, h = fits.getdata(folder/'average.fit', header=True)
    assert h['BITPIX'] == -32 and np.isfinite(z).all() and z.ndim == 2
    assert all(sha(folder/file) == digest for file, digest in run['intermediate'].items())
    return run, z.astype('f4')


def siril_sampling(folder, expected, scale, image, tracked):
    total = np.zeros_like(image, dtype='f8')
    detail = []
    for i, p in enumerate(expected, 1):
        path = f'pp_light_{i:05}.fit'
        plane = fits.getdata(folder/path)
        target = fits.getdata(p).astype('f4')
        actual = (plane.astype('f8')*scale).astype('f4')
        item = compare(target, actual)
        bright = target > 80
        item['median_ratio'] = float(np.median(actual[bright]/target[bright])) if bright.any() else None
        detail.append(item)
        data = fits.getdata(folder/('r_'+path)) if tracked else plane
        assert data.shape == total.shape and np.isfinite(data).all()
        total += data
    return dict(corrected=detail, own_mean=compare((total/len(expected)).astype('f4'), image))


def score(folder, name, tracked, expected, pos, rejected, scales, motion, truth_profile):
    plan = json.loads((folder/'paired.json').read_bytes())[name]
    root = folder/'warm'/name
    job, image = product(root)
    assert job == plan['warm']
    ok = plan['completed'] == 5 and plan['distinct_pixels'] == 1 and job['produced']
    result = dict(repeatable=ok, assisted=job['assisted'], produced=job['produced'])
    if image is None:
        result.update(failure=job['failure'], checks=assessment(result, tracked))
        return result
    shifts = np.zeros((len(expected), 2))
    factor = 1.
    scale_known = True
    if name == 'siril':
        # The fixed Siril convention must agree with the calibrated light.
        # Do not fit a photometric factor to either stacked result.
        factor = 65535.*scales['whole']/scales['center']
        result['intermediate'] = siril_sampling(root, expected, factor, image, tracked)
        ratios = [r['median_ratio'] for r in result['intermediate']['corrected']]
        scale_known = all(v is not None and abs(v-1.) < .001 for v in ratios)
    item = dict(comparable=scale_known, scale_to_adu=factor)
    if tracked:
        if name == 'blood':
            shifts = offsets(folder.parent/'reports', motion)
            item['track'] = motion['methods']['utc_refined']
        else:
            xy = np.array(job['psf'])
            shifts = xy-xy[0]
            if pos is not None:
                item['track'] = quality.position_errors(xy, pos)
                item['track']['passed'] &= not rejected
    item['sampling'] = quality.signed_mean(expected, shifts, image, scale=factor)
    if pos is not None and tracked and scale_known:
        item['profile'] = quality.profile(image.astype('f8')*factor, pos[0])
        item['relative'] = quality.relative(item['profile'], truth_profile)
    result['score'] = item
    result['checks'] = assessment(result, tracked)
    if tracked:
        result['celestial_wcs'] = job['celestial_wcs']
    return result


def compare_case(group, frames, pos, folder):
    motion = json.loads((folder/'reports/motion.json').read_bytes())
    ids = [f['id'] for f in frames]
    assert motion['ids'] == ids
    rejected = [item for item in pos['failures'] if item[0] in ids]
    assert motion['reference_failures'] == rejected
    measured = all(isinstance(f.get('target'), dict) for f in frames)
    xy = truth(frames)[0] if measured else None
    result = dict(ids=ids, identity_failures=rejected, measured=measured, cases={})
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        expected, scales = reference_images(group, Path(tmp))
        result['scales'] = scales
        ideal = None
        if measured:
            image, _ = reference(expected, xy-xy[0])
            ideal = quality.profile(image, xy[0])
            result.update(ideal=ideal, unstacked=quality.unstacked(expected, xy))
        for key in ('unaligned', 'tracked'):
            tracked = key == 'tracked'
            if tracked and 'blocked' in motion:
                result['cases'][key] = dict(blocked=motion['blocked'])
                continue
            root = folder/key
            lock = json.loads((root/'lock.json').read_bytes())
            assert lock['motion'] == sha(folder/'reports/motion.json')
            result['cases'][key] = {}
            for name in ('blood', 'siril'):
                row = score(root, name, tracked, expected, xy, rejected, scales, motion, ideal)
                print(folder.name, key, name, row['checks'], flush=True)
                result['cases'][key][name] = row
    write(folder/'quality.json', result)
    return result
