"""Cross-midnight signed control for the same large-grid browser and CLI route."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import numpy as np
from astropy.io import fits


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def control(cli, dest):
    dest.mkdir()
    raw = dest/'raw'
    raw.mkdir()
    cut = dest/'cut'
    cut.mkdir()
    rows = []
    order = ['light', 'light', 'bias', 'dark', 'flat', 'bias']
    values = [12, 28, 25, 26, 28, 25]
    for i, (role, level) in enumerate(zip(order, values, strict=True)):
        control = i == len(order)-1
        w, h = (16, 8) if control else (4177, 3001)
        name = f'{role}-{i}.fits'
        header = fits.Header()
        header['OBJECT'] = 'Control'
        header['IMAGETYP'] = role
        header['DATE-OBS'] = f'2025-01-02T00:0{i}:00' if i < 2 else f'2025-01-01T23:5{i}:00'
        header['EXPTIME'] = 300 if role in ('dark', 'light') else 0 if role == 'bias' else 2
        header['FILTER'] = 'Ha'
        header['INSTRUME'] = 'Control'
        header['GAIN'] = 1.0
        header['CCDSUM'] = '1 1'
        header['CCDSTEMP'] = -5.0
        header['TRIMSEC'] = f'[1:{w-1},2:{h}]'
        data = np.full((h, w), level, np.uint8)
        if role == 'flat':
            data[:, :24] = 24
        if role == 'light':
            data[:, 24:] += (np.arange(w-24, dtype=np.uint32) % 17).astype(np.uint8)
        fits.writeto(raw/name, data, header)
        rows.append([name, digest(raw/name), role[0].upper(), not control])
    included = [x[0] for x in rows if x[3]]
    subprocess.run([cli, 'batch', cut, '{name}.fits', 'trimsec=24,0,0,0', '--',
                    *(raw/name for name in included)], check=True)
    master = dest/'reference.fit'
    subprocess.run([cli, 'calibrate', 'LLBDF', 'mean', master, '--masters=median:median:median:night',
                    *(cut/name for name in included)], check=True)
    data = fits.getdata(master, memmap=True)
    assert data.shape == (3000, 4152)
    predicted = (np.arange(4152) % 17 - 6).astype('f4')
    assert np.all(data == predicted[None, :])
    for name in included:
        assert np.array_equal(fits.getdata(cut/name), fits.getdata(raw/name)[1:, 24:4176])
    print('Synthetic control', data.shape, 'negatives', np.count_nonzero(data < 0), digest(master))
    receipt = dict(rows=rows, sha256=digest(master), shape=[4152, 3000], field=False)
    (dest/'check.json').write_text(json.dumps(receipt)+'\n')


def field(raw, historical, dest):
    """Reuse the pinned NumPy-equal plane, add the current detector footprint."""
    assert digest(historical) == '25f4f6fcfa353d238076ff06458a3cecbfd3667893354609c59c3405f6ce2ff2'
    manifest = json.loads((Path(__file__).resolve().parents[1]/'tracking/lco-night.json').read_text())
    rows, common = [], None
    for item in manifest:
        name = f"{item['id']}.fits.fz"
        selected = item['split'] != 'control'
        rows.append([name, item['sha256'], item['role'], selected])
        if selected:
            h = fits.getheader(raw/name, 1)
            assert h['TRIMSEC'] == '[1:9576,35:6422]' and h['CCDSEC'] == '[1:9600,1:6422]'
            assert h['CONFMODE'] == 'full_frame' and h['CCDSUM'] == '1 1'
            cards = b''.join(c.image.encode('ascii') for c in h.cards if c.keyword in ('CONFMODE','CCDSUM'))
            if common is None:
                common = cards
            assert common == cards and len(cards) == 160
    assert len(rows) == 111 and sum(x[3] for x in rows) == 62
    dest.mkdir()
    master = dest/'reference.fit'
    with historical.open('rb') as previous, master.open('xb') as out:
        header = previous.read(2880)
        assert header[400:] == b'END'.ljust(2480)
        out.write(header[:400])
        out.write(common)
        out.write(b"BMGRID  = '9600,6422,24,34,1,2'".ljust(80))
        out.write(b"BMCCDSEC= '[1:9600,1:6422]'".ljust(80))
        out.write(b'END'.ljust(2160))
        shutil.copyfileobj(previous, out, length=1048576)
    data = fits.getdata(master, memmap=True)
    assert data.shape == (6388, 9552)
    assert sum(np.count_nonzero(data[i:i+64] < 0) for i in range(0, 6388, 64)) == 726434
    receipt = dict(rows=rows, sha256=digest(master), shape=[9552, 6388], field=True)
    (dest/'check.json').write_text(json.dumps(receipt)+'\n')
    print('Expected current NGC 1365 FITS', receipt['sha256'])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    if sys.argv[1] == '--field':
        field(*(Path(p).resolve() for p in sys.argv[2:]))
    else:
        control(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
