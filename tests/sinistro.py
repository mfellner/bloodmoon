"""Verify the frozen public 2024 ON and 2024 MK frames and their four amplifier images.

CFITSIO must reconstruct the original HDU header before checking ZHECKSUM.
Astropy's synthesized compressed-image header loses part of the BZERO card.
Never distribute images or signed archive links.
"""
import argparse
import ctypes
from datetime import datetime
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np
from astropy.io import fits
from apophis import acquire
from dslr import sha
from flip_siril import write


LOCK = Path(__file__).resolve().parents[1]/'tracking/2024-on-plan.json'
DIGEST = '483b7bc5f219ea00ec457bf7977a20c58e562db8825a395b19aaa5576cbf9442'
SECTIONS = ['[1025:2048,3072:2049]', '[1025:2048,1025:2048]',
            '[3072:2049,1025:2048]', '[3072:2049,3072:2049]']


# Only these camera modes, targets and nights are admitted.
REQUESTS = {
    'development': ('2024 ON', 3634646, 103, 'fa03', -90., 10),
    'validation': ('2024 ON', 3636923, 81, 'fa20', -80., 5),
    'mk': ('2024 MK', 3581576, 102, 'fa20', -90., 5),
}
MANIFESTS = {
    '2024 ON': (DIGEST, 184, '3d79fb2f59a169087d3cf8a5cb6993a0370b3d53afedfba1a436e22d29f75fba', 49),
    '2024 MK': ('2fb8f03b1d0bc969c1fc5f6c31b5135f67947ed5fa95744f3a694020e9635c41', 102,
                'efc33e3d58af3bf2df0d9c9a37b0d2eeb538c132b955414e7cc64308a8c5130b', 22),
}


def manifest(split, calibration=False):
    target = REQUESTS[split][0]
    part = 'calibrations' if calibration else 'plan'
    name = target.lower().replace(' ', '-')
    plan = LOCK.with_name(f'{name}-{part}.json')
    config = MANIFESTS[target]
    checksum, total = config[2:] if calibration else config[:2]
    assert sha(plan) == checksum
    rows = json.loads(plan.read_bytes())
    assert len({r[0] for r in rows}) == len({r[4] for r in rows}) == len(rows) == total
    return [r for r in rows if r[6] == split]


def selection(split):
    selected = manifest(split)
    _, request, count, *_ = REQUESTS[split]
    assert len(selected) == count and all(len(r) == 7 and r[5] == request for r in selected)
    assert all(l[2] < r[2] for l, r in zip(selected, selected[1:]))
    return selected


def calibrations(split):
    out = manifest(split, True)
    assert [r[7] for r in out] == ['BIAS']*17+['SKYFLAT']*REQUESTS[split][5]
    assert all(r[3] == 0 if r[7] == 'BIAS' else r[3] > 0 for r in out)
    assert not {r[0] for r in out} & {r[0] for r in selection(split)}
    return out


def inflate(lib, source, dest):
    """Unpack without replacing any checksum or entering image scaling mode."""
    inp, out = ctypes.c_void_p(), ctypes.c_void_p()
    status = ctypes.c_int(0)

    def call(f, *args):
        code = f(*args, ctypes.byref(status))
        if code or status.value:
            raise ValueError(f.__name__, code, status.value)

    def close(handle):
        s = ctypes.c_int(0)
        if lib.ffclos(handle, ctypes.byref(s)) or s.value:
            raise ValueError('CFITSIO close', s.value)

    call(lib.ffopen, ctypes.byref(inp), bytes(source), 0)
    try:
        assert not dest.exists()
        call(lib.ffinit, ctypes.byref(out), bytes(dest))
        try:
            call(lib.ffcopy, inp, out, 0)
            for k in range(2, 6):
                kind = ctypes.c_int(0)
                call(lib.ffmahd, inp, k, ctypes.byref(kind))
                call(lib.fits_img_decompress, inp, out)
        finally:
            close(out)
    finally:
        close(inp)


def verify_hdus(hdus):
    assert len(hdus) == 5
    for i, hdu in enumerate(hdus):
        assert hdu.verify_checksum() == hdu.verify_datasum() == 1, (i, 'checksum')
        assert hdu.header.count('CHECKSUM') == hdu.header.count('DATASUM') == 1
        if i:
            assert hdu.name == 'SCI' and hdu.header['EXTVER'] == i


def verify(lib, source, row, folder):
    with fits.open(source, disable_image_compression=True) as stored:
        verify_hdus(stored)
        original = [(h.header['ZHECKSUM'], h.header['ZDATASUM']) for h in stored[1:]]
        assert all(h.header['ZCMPTYPE'] == 'RICE_1' and h.header['ZBITPIX'] == 16 for h in stored[1:])
    dest = folder/'unpacked.fits'
    inflate(lib, source, dest)
    with fits.open(dest) as hdus, fits.open(source) as check:
        verify_hdus(hdus)
        assert original == [(h.header['CHECKSUM'], h.header['DATASUM']) for h in hdus[1:]]
        primary = hdus[0].header
        assert (primary['NAXIS'], primary['NAXIS1'], primary['NAXIS2']) == (2, 0, 0)
        kind = 'EXPOSE' if len(row) == 7 else row[7]
        assert primary['OBSTYPE'] == kind
        target, _, _, camera, temp, _ = REQUESTS[row[6]]
        assert primary['INSTRUME'] == camera and primary['CCDSTEMP'] == temp
        assert primary['FILTER'] == ('U' if kind == 'BIAS' else 'w')
        if kind == 'EXPOSE':
            assert primary['OBJECT'] == target and primary['TIMESYS'] == 'UTC'
            assert primary['SATURATE'] >= primary['MAXLIN'] > 0
        assert primary['AMPMASK'] == 15
        assert primary['CCDSUM'] == '2 2' and primary['CONFMODE'] == 'central_2k_2x2'
        assert primary['EXPTIME'] == row[3]
        assert datetime.fromisoformat(primary['DATE-OBS']) == datetime.fromisoformat(row[2]).replace(tzinfo=None)
        assert (primary['TRIMSEC'], primary['CCDSEC'].replace(' ', '')) == (
            '[1:1024,1:1024]', '[1025:3072,1025:3072]')
        gains, hashes = [], []
        for i, hdu in enumerate(hdus[1:], 1):
            h = hdu.header
            assert h['CCDSUM'] == '2 2' and h['DETSEC'] == SECTIONS[i-1]
            assert h['BIASSEC'] == '[520:540,1:512]' and h['DATASEC'] == '[1:512,1:512]'
            assert h['BZERO'] == 32768 and h['BITPIX'] == 16
            assert 0 < h['GAIN'] < 100 and hdu.data.shape == (522, 544)
            gains.append(h['GAIN'])
            np.testing.assert_array_equal(hdu.data, check[i].data)
            hashes.append(hashlib.sha256(hdu.data.astype('>u2').tobytes()).hexdigest())
    return dict(gains=gains, raw_planes=hashes)


def receive(lib, raw, row, fetch):
    i, name, stamp, _, md5, number = row[:6]
    extra = dict(OBJECT=REQUESTS[row[6]][0], OBSTYPE='EXPOSE') if len(row) == 7 else dict(OBSTYPE=row[7])
    record = acquire(raw, dict(id=i, filename=name, md5=md5, RLEVEL=0,
                               REQNUM=number, DATE_OBS=stamp, **extra), fetch)
    with tempfile.TemporaryDirectory(dir=raw) as tmp:
        record.update(verify(lib, raw/name, row, Path(tmp)))
    assert sha(raw/name) == record['sha256']
    return record


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('library', type=Path, help='Path to a trusted local CFITSIO dynamic library')
    arg.add_argument('raw', type=Path)
    arg.add_argument('out', type=Path)
    arg.add_argument('--split', choices=tuple(REQUESTS), default='development')
    arg.add_argument('--first', action='store_true')
    arg.add_argument('--calibrations', action='store_true')
    arg.add_argument('--fetch', action='store_true')
    a = arg.parse_args()
    if a.first and a.split != 'development':
        arg.error('Validation uses the full set')
    rows = calibrations(a.split) if a.calibrations else selection(a.split)
    raw = a.raw.resolve()
    raw.mkdir(exist_ok=True)
    lib = ctypes.CDLL(str(a.library.resolve(strict=True)))
    records, failures = [], []
    for row in rows[:1] if a.first else rows:
        try:
            rec = receive(lib, raw, row, a.fetch)
            print(row[0], rec['size'], rec['sha256'], flush=True)
            records.append(rec)
        except (RuntimeError, ValueError, AssertionError, OSError, KeyError) as e:
            if a.first:
                raise
            print('Failure', row[0], type(e).__name__, flush=True)
            failures.append([row[0], type(e).__name__])
    write(a.out, dict(split=a.split, records=records, failures=failures))
    print(len(records), 'verified', len(failures), 'failed', flush=True)
    assert not failures, failures


if __name__ == '__main__':
    main()
