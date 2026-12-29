"""Independent ADU and noise reference on the locked 2024 ON detector."""
import hashlib
import json

import numpy as np
from astropy.io import fits

from dslr import sha
from sinistro import calibrations, selection
from sinistro_cli import detector


RECEIPTS = {
    'development': ('d82a67e19f111261ef42489a103a0ba716cdf9d2533990c6dcfc6d30ffd8a764',
                    '4d34cb41709939d65fd63c8406bce37455957f6b61e6199e04a602311cc7ab9a')
}


def gain_map(gains, side=512):
    a, b, c, d = map(float, gains)
    if not all(0 < x < 100 for x in (a, b, c, d)):
        raise ValueError('invalid gain')
    return np.repeat(np.repeat([[b, c], [a, d]], side, axis=0), side, axis=1)


def require_receipt(report, split, rows):
    assert report['split'] == split and not report['failures']
    rec = report['records']
    assert [r['id'] for r in rec] == [r[0] for r in rows] and len(rows) == len({r[0] for r in rows})
    for r in rec:
        assert len(r['sha256']) == 64 and len(r['raw_planes']) == len(r['gains']) == 4
        assert all(len(q) == 64 for q in r['raw_planes'])
    return rec


def verify(raw, rows, records):
    for row, rec in zip(rows, records, strict=True):
        p = raw / row[1]
        assert p.stat().st_size == rec['size'] and sha(p) == rec['sha256']
        assert hashlib.md5(p.read_bytes()).hexdigest() == row[4]


def inventory(raw, split, lights, cal):
    if split in RECEIPTS:
        assert (sha(lights), sha(cal)) == RECEIPTS[split]
    rows = selection(split)
    refs = calibrations(split)
    sources = require_receipt(json.loads(lights.read_bytes()), split, rows)
    standards = require_receipt(json.loads(cal.read_bytes()), split, refs)
    joined = sources+standards
    verify(raw, rows+refs, joined)
    assert all(r['gains'] == sources[0]['gains'] for r in joined)
    return rows, refs, joined


class Calibration:
    """Median detector masters. Propagate noise conditional on flat rank order."""
    def __init__(self, biases, flats):
        if (biases.ndim != 3 or flats.ndim != 3 or biases.shape[1:] != flats.shape[1:]
                or min(len(biases), len(flats)) < 2):
            raise ValueError('incompatible calibration planes')
        self.bias = np.median(biases, axis=0).astype('f4')
        self.flat = np.median(flats, axis=0).astype('f4')-self.bias
        if not np.all(np.isfinite(self.flat) & (self.flat > 0)):
            raise ValueError('invalid master response')
        self.mean = float(self.flat.mean(dtype='f8'))
        self.divisor = (self.flat.astype('f8')/self.mean).astype('f4')
        # Common-level biases can contain outliers. Estimate normal-equivalent
        # variance from MAD. Apply a single-read noise floor when using it.
        self.bias_var = (1.4826*np.median(abs(biases-self.bias), axis=0).astype('f8'))**2
        self.bias_factor = np.pi/(2*len(biases))
        self.bias_var *= self.bias_factor
        # Twilight levels are different. Locally one (odd) or two (even)
        # central order statistics enter, rather than a mean of all flats.
        self.flat_factor = 1. if len(flats) % 2 else .5

    def light(self, light, gains, read, limit):
        if (light.shape != self.flat.shape or gains.shape != light.shape
                or not 0 < read < 1000 or not 0 < limit <= 65535):
            raise ValueError('bad light metadata')
        net = light.astype('f4')-self.bias
        z = net/self.divisor
        rn = (read/gains)**2
        var_light = np.maximum(net, 0.)/gains + rn
        var_bias = np.maximum(self.bias_var, self.bias_factor*rn)
        var_flat = self.flat_factor*(self.flat/gains+rn)
        # The bias in both numerator and denominator is the same random
        # variable. Treat the single global normalization as fixed.
        ratio = z.astype('f8')/self.mean
        var = (var_light+(1-ratio)**2*var_bias+ratio**2*var_flat)/self.divisor.astype('f8')**2
        mask = (light >= limit) | (self.flat+self.bias >= limit) | (self.bias >= limit)
        mask |= ~np.isfinite(var) | (var <= 0.) | ~np.isfinite(z)
        return z, np.sqrt(var), mask


def edge_rows(response, allow_section):
    """Reject the entire acquisition unless the exact locked condition holds."""
    if response.shape != (1024, 1024) or not np.isfinite(response).all():
        raise ValueError('invalid detector shape or nonfinite response')
    if (response > 0).all():
        return 0
    if allow_section and (response[[0, -1]] <= 0).all() and (response[1:-1] > 0).all():
        return 1
    raise ValueError('invalid master response')


def section(a, edge):
    assert edge in (0, 1) and a.shape[-2:] == (1024, 1024)
    return a[..., edge:1024-edge, :]


def masters(raw, refs, allow_section=False):
    def stack(k):
        subset = [raw/r[1] for r in refs if r[7] == k]
        return np.stack([detector(p) for p in subset])
    bias, flat = stack('BIAS'), stack('SKYFLAT')
    response = np.median(flat, axis=0).astype('f4')-np.median(bias, axis=0).astype('f4')
    edge = edge_rows(response, allow_section)
    return Calibration(section(bias, edge), section(flat, edge)), edge


def frame(raw, row, reference, gains):
    source = raw/row[1]
    h = fits.getheader(source)
    limit = min(h['MAXLIN'], h['SATURATE'])
    edge = (1024-reference.flat.shape[0])//2
    z, error, mask = reference.light(section(detector(source), edge), gains, h['RDNOISE'], limit)
    return h, z, error, mask, limit
