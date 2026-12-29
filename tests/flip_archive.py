"""Inventory a public transit archive without measuring any pixels.

Save a canonical UTC ordered receipt for the BM-031 checks. Extract only
after comparing the frozen receipt, always into a new private directory.
"""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
from pathlib import Path
import stat
import zipfile

from astropy.io import fits


def utc(h):
    value = h['DATE-OBS']
    if len(value) == 10:
        value += 'T' + h['TIME-OBS']
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    assert parsed.utcoffset() in (None, timedelta(0)), 'Expected UTC'
    return value, parsed.replace(tzinfo=timezone.utc)


def members(archive):
    seen = set()
    members = []
    for z in archive.infolist():
        if z.is_dir():
            continue
        name = z.filename
        assert name.isascii() and name.isprintable() and not name.startswith('.')
        assert name == Path(name).name and '\\' not in name
        assert not stat.S_ISLNK(z.external_attr >> 16)
        assert Path(name).suffix.lower() in ('.fts', '.fit', '.fits')
        assert name.casefold() not in seen and len(seen) < 1600
        assert 2880 <= z.file_size <= 64 * 1024**2
        seen.add(name.casefold())
        members.append(z)
    assert members and sum(z.file_size for z in members) <= 6 * 1024**3
    return members


def survey(archive):
    rows, counts, cameras = [], Counter(), Counter()
    for entry in members(archive):
        content = archive.read(entry)
        h = fits.getheader(io.BytesIO(content))
        stamp, t = utc(h)
        day = (t-timedelta(hours=12)).date().isoformat()
        kind = h.get('IMAGETYP', h.get('FRAME'))
        seconds = h.get('EXPTIME', h.get('EXPOSURE'))
        assert h['SIMPLE'] and h['NAXIS'] == 2 and kind and seconds is not None
        row = [entry.filename, hashlib.sha256(content).hexdigest(), kind, stamp, day, seconds]
        rows.append((t, row))
        counts[(day, kind, seconds, h['NAXIS1'], h['NAXIS2'])] += 1
        cameras[(h.get('INSTRUME'), h.get('FILTER'), h.get('PIERSIDE'))] += 1
    rows.sort()
    assert len({t for t, _ in rows}) == len(rows)
    print('Camera, band and pier cards', cameras)
    for k, v in counts.most_common():
        print(*k, 'frames', v)
    lights = [r for t, r in rows if r[2].startswith('L')]
    print('Lights', len(lights), lights[0][3], lights[-1][3])
    return [r for t, r in rows]


def serialize(rows):
    return ('[\n'+',\n'.join('  '+json.dumps(row, separators=(',', ':')) for row in rows)+'\n]\n').encode()


def extract(archive, rows, expected, dest):
    assert hashlib.sha256(serialize(rows)).hexdigest() == expected
    dest.mkdir(mode=0o700)
    for name, digest, *_ in rows:
        path = dest/name
        data = archive.read(name)
        assert hashlib.sha256(data).hexdigest() == digest
        with path.open('xb') as f:
            f.write(data)
        path.chmod(0o400)


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('archive', type=Path)
    arg.add_argument('output', type=Path)
    arg.add_argument('--extract-with-digest', help='Required inventory SHA-256 for extraction')
    a = arg.parse_args()
    with zipfile.ZipFile(a.archive) as source:
        rows = survey(source)
        data = serialize(rows)
        print('Inventory SHA-256', hashlib.sha256(data).hexdigest())
        if a.extract_with_digest:
            extract(source, rows, a.extract_with_digest, a.output)
        else:
            with a.output.open('xb') as f:
                f.write(data)


if __name__ == '__main__':
    main()
