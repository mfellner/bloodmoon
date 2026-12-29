"""Audit repeated Omega Centauri products and retain failed controls in the ledger."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import tempfile

from astropy.io import fits
import numpy as np

import field
import field_siril
import field_stack
import omega


def samples(p):
    return hashlib.sha256(fits.getdata(p).astype('>f4').tobytes()).hexdigest()


def common_widths(cli, root, pair, old, new):
    # Refit the exact same stars in all three images. Keep the primary
    # pairwise tests in field_siril independent of this descriptive subset.
    files = [root/name/'input.fit' for name in pair]
    matches, _, _ = field.table(cli, 'pairs', *files)
    xy, uv = [np.array([[float(r[k]) for k in cols] for r in matches])
              for cols in [('x','y'), ('u','v')]]
    points, q = field_stack.external_points(root, *pair, xy, uv, False)
    def inside(p):
        return (p.min(axis=1)>16) & (p.max(axis=1)<997)
    points = points[inside(points) & inside(q)]
    arrays = [fits.getdata(old), field_siril.independent_wcs(*files), fits.getdata(new)]
    widths = np.array([field_stack.widths(field_stack.stars(a, points)[3]) for a in arrays])
    mask = np.isfinite(widths).all(axis=0)
    assert mask.sum() >= 50
    return dict(count=int(mask.sum()), **dict(zip(('previous','wcslib','candidate'),
                np.median(widths[:,mask],axis=1).round(5).tolist())))


def summarize(trials):
    good = [r for r in trials if r['success']]
    times = [r['seconds'] for r in good]
    return dict(attempted=len(trials), completed=len(good),
                seconds=[min(times), statistics.median(times), max(times)],
                max_rss=max(r['bytes'] for r in good),
                max_retained=max(r['retained_bytes'] for r in good))


def audit(args):
    root = args.sources/'validation'
    result = dict(built=omega.sha(args.cli), candidate=omega.sha(args.candidate),
                  siril=omega.sha(args.siril), pairs=[], summary={})
    totals = {mode:{'blood':[], 'siril':[]} for mode in ('plain','sip')}
    for i, pair in enumerate(field.VALIDATION, 1):
        inputs = [root/name/'input.fit' for name in pair]
        original = [omega.sha(p) for p in inputs]
        output = args.repeat/'repeat-stack'/'validation'/('-'.join(pair)+'.fit')
        old = args.archive_plain/'validation'/str(i)/'0'/'blood.fit'
        entry = dict(pair=pair, inputs=original, pixels=samples(output),
                     previous_pixels=samples(old),
                     common=common_widths(args.cli,root,pair,old,output))
        with tempfile.TemporaryDirectory() as tmp:
            check = Path(tmp)/'replay.fit'
            field_stack.run(args.cli, 'stack', 'mean', check, '--field', *inputs)
            assert omega.sha(check) == omega.sha(output)
        for mode, archive in [('plain',args.archive_plain), ('sip',args.archive_sip)]:
            historical = archive/'validation'/str(i)/'0'
            assert samples(historical/'blood.fit') == entry['previous_pixels']
            target = args.repeat/('repeat-'+mode)/'validation'/str(i)
            stats = json.loads((target/'statistics.json').read_bytes())
            assert all(all(stats[key]['checks'].values()) for key in ('blood','wcslib'))
            attempts = []
            for n in range(5):
                trial = json.loads((target/f'{n}.json').read_bytes())
                for folder in (historical,target/str(n)):
                    assert [omega.sha(folder/f'field_{j:05}.fit') for j in (1,2)] == original
                assert trial['blood']['pixels'] == entry['pixels']
                for app, product in [('blood','blood.fit'),('siril','average.fit')]:
                    path = target/str(n)/product
                    run = trial[app]
                    assert path.exists() == run['success']
                    if run['success']:
                        assert run['pixels'] == samples(path)
                    else:
                        assert app=='siril' and run['reason']=='No registration'
                    totals[mode][app].append(run)
                attempts.append(trial)
            assert len({t['siril'].get('pixels') for t in attempts}) == 1
            assert ('siril_wcs' in stats) == attempts[0]['siril']['success']
            entry[mode] = dict(metrics=stats, trials=attempts)
        assert [omega.sha(p) for p in inputs] == original
        result['pairs'].append(entry)
        print(i, entry['common'], entry['sip']['metrics'].get('siril_wcs',{}).get('nwidth'))
    for mode, runs in totals.items():
        result['summary'][mode] = {app:summarize(rows) for app,rows in runs.items()}
    print(result['summary'])
    return result


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for key in ('cli','candidate','siril','sources','repeat','archive_plain','archive_sip','output'):
        arg.add_argument(key, type=Path)
    args = arg.parse_args()
    report = audit(args)
    with args.output.open('x') as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write('\n')
