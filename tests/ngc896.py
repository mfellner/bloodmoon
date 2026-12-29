"""Fetch only the locked public NGC 896 split. No image products are distributed."""
import argparse
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path

from astropy.io import fits

from apophis import acquire
from dslr import sha
from flip_siril import write

PLAN = Path(__file__).resolve().parents[1]/'tracking/ngc896-plan.json'
DIGEST = 'd43c25f9cafef0539d6af05c755334e09a4f7db7c4baa28ec3f33e819851a7b6'
NIGHT = '--masters=median:median:median:night'


def inventory(split):
    assert sha(PLAN) == DIGEST and split in ('development', 'validation')
    rows = json.loads(PLAN.read_bytes())
    # One full-frame dark is sufficient for the mismatched-size input test.
    # The remaining full-frame controls are public header checks only.
    wrong = min(r[0] for r in rows if r[3] == 'D' and r[6] == 9600)
    use = [r for r in rows if r[7] in ('shared', split)]
    use.sort(key=lambda r: ('LBDF'.index(r[3]), r[2]))
    controls = [r for r in rows if r[0] == wrong or (r[7] == 'control' and r[6] == 2400)]
    assert ''.join(r[3] for r in use) == 'LLL'+'B'*34+'D'*10+'F'*5
    assert len(controls) == 4 and len({r[0] for r in rows}) == 113
    return use, controls


def verify(p, row):
    _, name, stamp, role, seconds, band, width, _, _ = row
    assert p.name == name
    h = fits.getheader(p, 1)
    date = datetime.fromisoformat(h['DATE-OBS']).replace(tzinfo=timezone.utc)
    assert date == datetime.fromisoformat(stamp)
    assert (date-timedelta(hours=12)).date().isoformat() == '2026-11-08'
    assert h['OBSTYPE'] == dict(B='BIAS', L='EXPOSE', F='SKYFLAT', D='DARK')[role]
    assert (h['INSTRUME'], h['GAIN'], h['CCDSUM']) == ('sq32', .77, '1 1')
    assert (h['FILTER'], h['EXPTIME']) == (band, seconds)
    assert h['NAXIS1'] == width and h['NAXIS2'] == (2400 if width == 2400 else 6422)
    assert h['NSUBREAD'] == 1 and not h['SUBREAD'] and h['BITPIX'] == 16
    if width == 2400:
        assert h['CONFMODE'] == 'central30x30' and h['TRIMSEC'] == '[1:2400,1:2400]'
    else:
        assert h['CONFMODE'] == 'full_frame'
    if role == 'L':
        assert h['OBJECT'] == 'NGC 896' and seconds == 300
    if role == 'D':
        assert seconds == 300
    return (h['CCDSTEMP'], h['CCDSEC'], h['DETSEC'], h['DATASEC'])


def check(raw, split, fetch=False):
    use, controls = inventory(split)
    records, settings = [], []
    for row in use + controls:
        i, name, _, _, _, _, width, _, md5 = row
        record = acquire(raw, dict(id=i, filename=name, md5=md5, RLEVEL=0), fetch)
        setting = verify(raw/name, row)
        if width == 2400:
            settings.append(setting)
        records.append(record)
        if fetch:
            print(len(records), i, record['size'], flush=True)
    assert len(set(settings)) == 1
    print(split, 'verified', len(records), 'camera temperature and geometry', settings[0])
    return records


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('raw', type=Path)
    arg.add_argument('out', type=Path)
    arg.add_argument('--split', choices=['development', 'validation'], default='development')
    arg.add_argument('--fetch', action='store_true')
    args = arg.parse_args()
    args.raw.mkdir(exist_ok=True)
    write(args.out, check(args.raw, args.split, args.fetch))
