"""Audit the fixed PDS4 labels for Didymos independently of the FITS payloads."""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from standards import fetch, verified_file


BASE = 'https://pds-smallbodies.astro.umd.edu/holdings/pds4-dart_teleobs-v2.0/data_lcogtcal/'
GROUP = 'lcogt_1m0_10_fa16_20220731/'
PREFIX = 'cpt1m010-fa16-20220731-'
LID = 'urn:nasa:pds:dart_teleobs:data_lcogtcal:'
TRACK = Path(__file__).resolve().parents[1]/'tracking'
SOURCES = {
    'lcogt.csv': ('collection_data_lcogtcal.csv',
                  'de81ffaf17dc2e8dec9e19d5d02f7cb8c3c3a7a130fcf29e750d58d66329e32d'),
    'lco.md5': ('SUPPORT/CHECKSUM/current.md5',
                '372a3940d903b7422427b5d1f683dd5e210e0482ec5016c4edd0196a5616a26a')
}


def checked(cache, name, url, expected, download, size):
    def validate(blob):
        assert len(blob) <= size
        actual = hashlib.sha256(blob) if len(expected)==64 else hashlib.md5(blob)
        assert actual.hexdigest() == expected, name
    return verified_file(cache/name, download, size, lambda:fetch(url,size,120), validate)


def labels(cache, download=False):
    catalog, checks = [checked(cache, key, BASE+path, digest, download, 12<<20).decode()
                       for key, (path, digest) in SOURCES.items()]
    plan = [PREFIX+f'{n:04d}-e92' for n in range(146,212)]
    prefix = 'P,'+LID+PREFIX
    ids = sorted(r for r in catalog.splitlines() if r.startswith(prefix) and '-e92::' in r)
    assert ids == ['P,'+LID+k+'::1.0' for k in plan]
    data = [r.split() for r in checks.splitlines() if GROUP in r and PREFIX in r and '-e92.' in r]
    md5 = {name:checksum for checksum,name in data}
    assert len(data) == len(md5)
    assert sorted(k for k in md5 if k.endswith('.fits')) == [GROUP+k+'.fits' for k in plan]
    records = []
    for n,key in enumerate(plan,146):
        label = GROUP+key+'.xml'
        b = checked(cache, f'cpt{n}.xml', BASE+label, md5[label], download, 40000)
        e = ET.fromstring(b)
        def all_values(name):
            return [x.text.strip() for x in e.findall('.//{*}'+name)]
        def single(name):
            value, = all_values(name)
            return value
        assert single('logical_identifier') == LID+key
        assert '(65803) Didymos' in all_values('name')
        assert single('file_name') == key+'.fits'
        assert single('data_type') == 'IEEE754MSBSingle'
        assert all_values('offset') == ['0','25920'] and single('object_length') == '25920'
        assert all_values('axis_name') == ['Line','Sample']
        assert all_values('elements') == ['4096','4096']
        stamp = single('start_date_time')
        duration = float(single('exposure_duration'))
        band = single('filter_name')
        assert stamp.startswith('2022-07-31T') and stamp.endswith('Z')
        assert not records or records[-1]['start'] < stamp
        assert 149 < duration < 151 and band == ('w','rp')[(n-146)//3%2]
        records.append(dict(number=n, start=stamp, seconds=duration, band=band,
                            ra=float(single('right_ascension_angle')),
                            dec=float(single('declination_angle')),
                            label_sha256=hashlib.sha256(b).hexdigest(),
                            md5=md5[GROUP+key+'.fits']))
    assert len({r['md5'] for r in records}) == 66
    return records


def plan(band):
    assert band in ('w','rp')
    rows = json.loads((TRACK/'didymos-inputs.json').read_text())
    selected = [r for r in rows if r['band']==band]
    assert len(selected) == 33
    return selected


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cache',type=Path)
    arg.add_argument('--fetch',action='store_true')
    a = arg.parse_args()
    a.cache.mkdir(parents=True,exist_ok=True)
    records = labels(a.cache,a.fetch)
    assert records == json.loads((TRACK/'didymos-inputs.json').read_text())
    for band in ('w','rp'):
        selected = plan(band)
        print(band,len(selected),selected[0]['start'],selected[-1]['start'])
