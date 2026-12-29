"""Cross-host checks for the fixed NGC 896 roster. Default to artificial pixels."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from astropy.io import fits
import numpy as np
from scipy.ndimage import gaussian_filter
import mono_night
import ngc896
import sutherland
from dslr import sha
from flip_siril import write


def control(root, sources):
    root.mkdir()
    # Generate only the three development frames and their controls.
    # No field pixels are used here. Copy just the grouping information.
    keys = ('OBSTYPE', 'DATE-OBS', 'EXPTIME', 'INSTRUME', 'CCDSTEMP', 'GAIN',
            'CCDSUM', 'CONFMODE', 'FILTER', 'NSUBREAD', 'SUBREAD', 'OBJECT')
    side = 768
    rng = np.random.default_rng(4332)
    stars = np.zeros((side, side))
    for y in range(32, side-30, 45):
        for x in range(32, side-30, 45):
            dy, dx = rng.integers(-14, 15, 2)
            stars[y+dy, x+dx] = rng.integers(10_000, 80_000)
    sky = np.rint(gaussian_filter(stars, 1.5)).astype(int)
    out = []
    for i, p in enumerate(sources):
        previous = fits.getheader(p, 1)
        h = fits.Header([previous.cards[k] for k in keys])
        code = dict(BIAS=100, DARK=110, SKYFLAT=10100, EXPOSE=500)[h['OBSTYPE']]
        size = side if previous['NAXIS1'] == 2400 else 96
        h['DATASEC'] = h['TRIMSEC'] = f'[1:{size},1:{size}]'
        a = rng.integers(code-3, code+4, (size, size))
        if code == 500:
            a += np.roll(sky, (2*i % 7, -(3*i % 10)), axis=(0, 1))
        file = root/f'control-{i:02}.fits.fz'
        fits.HDUList([fits.PrimaryHDU(), fits.CompImageHDU(
            a.astype('u2'), header=h, compression_type='RICE_1')]).writeto(file, checksum=True)
        out.append(file)
    return out


def prepare(cli, raw, receipt, out, field, split):
    sources, bad = mono_night.verify_sources(raw, split, receipt)
    all_files = [p for group in sources.values() for p in group]+bad
    before = list(map(sha, all_files))
    selected, controls = ngc896.inventory(split)
    roles = ''.join(r[3] for r in selected)
    assert roles == mono_night.roles(sources)
    assert [r[1] for r in selected+controls] == [p.name for p in all_files]
    out.mkdir()
    if field is None:
        assert split == 'development'
        roster = control(out/'control', all_files)
    else:
        lock = json.loads((field/'setup.json').read_text())
        assert lock['split'] == split and lock['cli'] == sha(cli)
        assert lock['plan'] == sha(ngc896.PLAN)
        assert lock['sha256'] == before and lock['receipt'] == sha(receipt)
        assert lock['scripts'] == mono_night.script_hashes()
        mono_night.require_audit(field)
        mono_night.require_pairs(field)
        roster = all_files
    rows = [[p.name, sha(p), r[3], i < len(selected)] for i, (p, r) in
            enumerate(zip(roster, selected+controls, strict=True))]
    master, report = out/'master.fit', out/'master.csv'
    inputs = roster[:len(selected)]
    if field is None:
        subprocess.run([cli, *sutherland.command(inputs, roles, master, '--similarity')], check=True, timeout=90)
        with report.open('xb') as f:
            subprocess.run([cli, 'registration', 'similarity', '--roles='+roles, ngc896.NIGHT, *inputs],
                           stdout=f, check=True, timeout=90)
    else:
        run = field/'pairs/warm/blood'
        shutil.copyfile(run/'average.fit', master)
        shutil.copyfile(field/'audit/registration.csv', report)
    uncalibrated = out/'raw.csv'
    with uncalibrated.open('xb') as f:
        subprocess.run([cli, 'registration', 'similarity', *inputs[:3]], stdout=f, check=True, timeout=90)
    assert report.read_bytes() != uncalibrated.read_bytes()
    assert before == list(map(sha, all_files))
    side = 2400 if field else 768
    assert fits.getdata(master, memmap=True).shape == (side, side)
    result = dict(rows=rows, sha256=sha(master), raw=sha(uncalibrated), calibrated=sha(report),
                  registered=True, shape=[side, side],
                  field=field is not None, split=split)
    write(out/'check.json', result)
    print(split, 'field' if field else 'synthetic', len(inputs), 'of', len(roster), result['sha256'])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    for key in ('cli', 'raw', 'receipt', 'out'):
        arg.add_argument(key, type=lambda s: Path(s).resolve())
    arg.add_argument('--field', type=Path)
    arg.add_argument('--split', choices=['development','validation'], default='development')
    a = arg.parse_args()
    if a.field is None and a.split != 'development':
        arg.error('Use development for the synthetic control')
    prepare(a.cli, a.raw, a.receipt, a.out, a.field, a.split)
