"""Failure controls for the read-only transit inventory."""
import hashlib
import io
from pathlib import Path
import tempfile
import zipfile

from astropy.io import fits
import numpy as np

from flip_archive import extract, members, serialize, survey


def rejected(work, exception=AssertionError):
    try:
        work()
    except exception:
        return
    raise AssertionError('Expected a refusal')


def example(time):
    buffer = io.BytesIO()
    header = fits.Header({'DATE-OBS': time, 'IMAGETYP': 'Light Frame', 'EXPTIME': 60.})
    fits.writeto(buffer, np.arange(144, dtype='i2').reshape(12, 12), header)
    return buffer.getvalue()


def archive(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as z:
        for name, payload in files:
            z.writestr(name, payload)
    return zipfile.ZipFile(buffer)


def test(folder):
    first = example('2017-10-05T23:59:49')
    last = example('2017-10-06T00:01:02')
    for paths in (['../sample.fit'], ['one/sample.fit'], ['a.fit','A.FIT'], ['.invisible.fit']):
        with archive([(name, first) for name in paths]) as z:
            rejected(lambda: members(z))
    with archive([('a.fit', first), ('b.fit', first)]) as z:
        rejected(lambda: survey(z))
    with archive([('b.fit', last), ('a.fit', first)]) as z:
        rows = survey(z)
        assert [r[0] for r in rows] == ['a.fit','b.fit']
        assert all(r[4] == '2017-10-05' for r in rows)
        dest = folder/'staged'
        digest = hashlib.sha256(serialize(rows)).hexdigest()
        rejected(lambda: extract(z, rows, '0'*64, dest))
        assert not dest.exists()
        extract(z, rows, digest, dest)
        assert (dest/'a.fit').read_bytes() == first and (dest/'b.fit').read_bytes() == last
        assert all(p.stat().st_mode & 0o222 == 0 for p in dest.iterdir())
        rejected(lambda: extract(z, rows, digest, dest), FileExistsError)
    print('Chronology, collisions, unsafe names, timestamps, digest, staging and refusal passed')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as folder:
        test(Path(folder))
