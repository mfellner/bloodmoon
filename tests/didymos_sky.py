"""Independent Didymos reference and sensitivities to two inconsistent FITS fields."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import quote, urlencode

from astropy.coordinates import SkyCoord
from astropy.time import Time, TimeDelta
import numpy as np
from scipy.spatial import cKDTree

from apophis_positions import API, COLUMNS, GAIA, PUBLIC, receive
from didymos_clock import SITE, clocks
from didymos_inputs import TRACK, fetch, verified_file


CATALOG = 'ce7753ce9efafee739039c10b764a17182053173a16489b9fcdeae223bf2fc86'
K91 = [20.8102, -32.3805409, 1.81179]
HEADER = [SITE[0],SITE[1],SITE[2]/1000]
PLACES = {'mpc':K91,'mjd':K91,'header':HEADER,'geo':[0,0,-6378.137]}


def catalogue(cache,download):
    args={**GAIA,'-c':'342.419 -20.938','-c.rd':.37,'-out.max':50000}
    def parse(data):
        lines=[s for s in data.decode().splitlines() if not s.startswith('#') and s.strip()]
        assert len(lines)==576 and lines[0].split('\t')==COLUMNS.split(',')
        rows=sorted(lines[3:],key=lambda row:int(row.split('\t')[0]))
        assert len(set(r.split('\t')[0] for r in rows))==len(rows)
        canonical=('\n'.join(lines[:3]+rows)+'\n').encode()
        assert hashlib.sha256(canonical).hexdigest()==CATALOG
        return np.array([[float(s) if s.strip() else np.nan for s in row.split('\t')[1:]]
                         for row in rows])
    data=verified_file(cache/'w-rp66-gaia.tsv',download,11000000,
                       lambda:fetch(PUBLIC+urlencode(args),11000000,120),parse)
    table=parse(data)
    assert np.isfinite(table[:,:2]).all() and table.shape==(573,11)
    ra,dec=np.deg2rad(table[:,:2].T)
    sphere=np.column_stack([np.cos(dec)*np.cos(ra),np.cos(dec)*np.sin(ra),np.sin(dec)])
    near=cKDTree(sphere).query(sphere,k=2)[0][:,1]
    ok=np.isfinite(table).all(axis=1)&(near>2*np.sin(np.deg2rad(15./3600)/2))
    ok&=(table[:,9]<1.4)&(abs(table[:,8])<10)
    ok&=np.max(table[:,[2,3,6,7]],axis=1)<=1.
    return table, ok&(table[:,10]>=12)&(table[:,10]<=15.5)


def ephemeris(cache,band,place,mid,download):
    params=dict(COMMAND='65803;',OBJ_DATA='NO',MAKE_EPHEM='YES',EPHEM_TYPE='OBSERVER',
                CENTER='K91@399',TLIST_TYPE='JD',TIME_TYPE='UT',QUANTITIES='1,3,9,36',
                CSV_FORMAT='YES',ANG_FORMAT='DEG',EXTRA_PREC='YES',
                CAL_FORMAT='JD',TIME_DIGITS='FRACSEC',REF_SYSTEM='ICRF')
    if place=='geo':
        params.update(CENTER='500@399')
    if place=='header':
        params.update(CENTER='coord@399',COORD_TYPE='GEODETIC',SITE_COORD=','.join(map(str,HEADER)))
    args={k:f"'{v}'" for k,v in params.items()}
    args.update(format='json',TLIST=' '.join(f"'{jd:.10f}'" for jd in mid.utc.jd))
    url=API+urlencode(args,quote_via=quote)

    def parse(data):
        j=json.loads(data)
        assert j['signature']['source']=='NASA/JPL Horizons API' and 'error' not in j
        text=j['result']
        assert 'Target body name: 65803 Didymos' in text and 'Center body name: Earth (399)' in text
        orbit=re.search(r'source: (JPL#\d+)',text)[1]
        assert orbit=='JPL#240'
        point=re.search(r'Center geodetic\s*:\s*([^{}]+)\s*\{',text)[1]
        site=list(map(float,point.strip().split(',')))
        np.testing.assert_allclose(site,PLACES[place],rtol=0,atol=2e-6)
        start,values=text.split('$$SOE')
        header=next(s for s in start.splitlines() if 'JDUT,' in s).replace(' ','').split(',')
        assert header[0].endswith('JDUT') and header[3:11]==[
            'R.A.___(ICRF)','DEC____(ICRF)','dRA*cosD','d(DEC)/dt','APmag','S-brt','RA_3sigma','DEC_3sigma']
        fields=values.split('$$EOE')[0].strip().splitlines()
        assert len(fields)==len(mid)==33
        v=np.array([[float(line.split(',')[i]) for i in [0,3,4,5,6,7,9,10]] for line in fields])
        assert np.isfinite(v).all() and np.all(np.diff(v[:,0])>0)
        assert np.max(np.abs(v[:,0]-mid.utc.jd))*86400<=.0002
        return v,dict(orbit=orbit,api=j['signature']['version'],
                      data=hashlib.sha256(v.astype('>f8').tobytes()).hexdigest())
    path=cache/f'did-{band}-{place}.json'
    return parse(verified_file(path,download,1048576,lambda:receive(url),parse))


def reference(cache,band,download=False):
    rows=[r for r in clocks(cache,download) if r['band']==band]
    assert len(rows)==33 and band in ('w','rp')
    stars,isolated=catalogue(cache,download)
    half=TimeDelta([r['seconds']/2 for r in rows],format='sec')
    mid=Time([r['start'] for r in rows],format='isot',scale='utc')+half
    alt=Time([r['mjd_obs'] for r in rows],format='mjd',scale='utc')+half
    points,hashes={},{}
    for place in PLACES:
        points[place],hashes[place]=ephemeris(cache,band,place,alt if place=='mjd' else mid,download)
    v=points['mpc']
    sky=SkyCoord(v[:,1],v[:,2],unit='deg')
    sig=np.linalg.norm(v[:,6:8],axis=1)
    assert max(sig)<=.1
    diffs={}
    for place in ['mjd','header','geo']:
        q=points[place]
        delta=sky.separation(SkyCoord(q[:,1],q[:,2],unit='deg')).arcsec
        diffs[place]=[float(x) for x in (min(delta),np.median(delta),max(delta))]
    record=dict(band=band,gaia=CATALOG,count=len(stars),controls=int(isolated.sum()),
                midpoints=len(rows),max_three_sigma_arcsec=float(max(sig)),
                alternative_arcsec=diffs,ephemeris=hashes)
    return (stars,isolated,mid,points),record


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cache',type=Path)
    arg.add_argument('output',type=Path)
    arg.add_argument('--fetch',action='store_true')
    a=arg.parse_args()
    records=[]
    for band in ['w','rp']:
        _,r=reference(a.cache,band,a.fetch)
        records.append(r)
        print(band,r['count'],r['controls'],r['max_three_sigma_arcsec'],r['alternative_arcsec'],flush=True)
    with a.output.open('x') as out:
        json.dump(records,out,indent=2)
        out.write('\n')
