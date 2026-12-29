"""Cross-check PDS4 labels with the 66 uncalibrated LCO headers. No image access."""
import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import statistics
import xml.etree.ElementTree as ET

from didymos_inputs import PREFIX, TRACK, labels, fetch, verified_file


API = 'https://archive-api.lco.global/frames/'
QUERY = '?REQNUM=2958450&OBSTYPE=EXPOSE&RLEVEL=0&limit=100'
SITE = (20.8100389, -32.3473417, 1760.)
CLOCKS = '61453b787887dc6f3beeeb5a17d32e7d62d073f81c260bab96fef7ad6ce9bbf1'
PLAN = '24028c7e9524b6a02c2c55d29e3fedb1d18834a5e5262d286b848fd1645abb58'
TIMES = ('DATE-OBS','EXPTIME','TIMESYS','UTSTART','UTSTOP','MJD-OBS')
KEYS = TIMES+('LONGITUD','LATITUDE','HEIGHT','ENCID','SITEID','TELID','DAY-OBS',
              'INSTRUME','FILTER','REQNUM')
INDEX = ('id','filename','DATE_OBS','EXPTIME','FILTER','RLEVEL','INSTRUME')


def capture(cache,name,url,download,select):
    def get():
        obj = json.loads(fetch(url,4<<20,60))
        return json.dumps(select(obj),sort_keys=True).encode()
    return json.loads(verified_file(cache/name,download,4<<20,get,json.loads))


def utc(text):
    return datetime.fromisoformat(text.removesuffix('Z')).replace(tzinfo=timezone.utc)


def compare(header, r, row, stop):
    assert header['TIMESYS']=='UTC' and header['DAY-OBS']=='20220731'
    assert int(header['REQNUM']) == 2958450 and header['ENCID']=='doma'
    assert header['SITEID']=='cpt' and header['TELID']=='1m0a' and header['INSTRUME']=='fa16'
    assert tuple(header[k] for k in ('LONGITUD','LATITUDE','HEIGHT'))==SITE
    assert header['FILTER']==row['band']==r['FILTER']
    start = utc(header['DATE-OBS'])
    assert header['DATE-OBS']=='2022-07-31T'+header['UTSTART']
    assert start == utc(r['DATE_OBS'])
    seconds = float(header['EXPTIME'])
    assert seconds == r['EXPTIME'] == row['seconds']
    end = utc('2022-07-31T'+header['UTSTOP'])
    assert start + timedelta(seconds=seconds)==end
    # The PDS4 label truncates both times to hundredths of a second.
    for t, stamp in [(start,row['start']),(end,stop)]:
        assert stamp.endswith('Z')
        assert timedelta(0) <= t-utc(stamp) < timedelta(milliseconds=10)
    mjd = datetime(1858,11,17,tzinfo=timezone.utc)+timedelta(days=float(header['MJD-OBS']))
    return (mjd-start).total_seconds()


def clocks(cache, download=False):
    lock = (TRACK/'didymos-inputs.json').read_bytes()
    assert hashlib.sha256(lock).hexdigest()==PLAN
    records = labels(cache,download)
    assert records == json.loads(lock)
    def select(packet):
        return sorted([{k:r[k] for k in INDEX} for r in packet['results']],key=lambda r:r['filename'])
    index = capture(cache,'origin.json',API+QUERY,download,select)
    assert len(index)==len({r['id'] for r in index})==66
    result=[]
    for row,r in zip(records,index,strict=True):
        n = row['number']
        assert r['filename'] == PREFIX+f'{n:04d}-e00.fits.fz'
        assert r['RLEVEL']==0 and r['INSTRUME']=='fa16'
        url=API+str(r['id'])+'/headers/'
        data=capture(cache,f'raw-{n}.json',url,download,lambda p:{k:p['data'][k] for k in KEYS})
        stop=ET.parse(cache/f'cpt{n}.xml').find('.//{*}stop_date_time').text
        offset=compare(data,r,row,stop)
        result.append(dict(number=n, archive=r['id'], band=row['band'], start=data['DATE-OBS'],
                           seconds=row['seconds'], mjd_obs=data['MJD-OBS'], mjd_delta_s=offset))
    assert hashlib.sha256((json.dumps(result,indent=2)+'\n').encode()).hexdigest()==CLOCKS
    return result


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cache',type=Path)
    arg.add_argument('--fetch',action='store_true')
    arg.add_argument('--record',type=Path)
    a=arg.parse_args()
    rows=clocks(a.cache,a.fetch)
    for band in ('w','rp'):
        values=[r['mjd_delta_s'] for r in rows if r['band']==band]
        print(band,len(values),'MJD-OBS minus DATE-OBS s',min(values),statistics.median(values),max(values))
    if a.record:
        with a.record.open('x') as out:
            json.dump(rows,out,indent=2)
            out.write('\n')
