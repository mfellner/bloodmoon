"""Prepare disjoint positional references and a local Hipparcos index input.

ESA Hipparcos, CDS I/239, distributed by NASA HEASARC. See tracking/sky-index.md.
No exposure, observation center or pointing metadata is used.
"""
import argparse
import gzip
from pathlib import Path
import warnings

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.time import Time
import astropy.units as u
from erfa import ErfaWarning

from omega import sha,verified

SOURCE='https://heasarc.gsfc.nasa.gov/FTP/heasarc/dbase/tdat_files/heasarc_hipparcos.tdat.gz'
DIGEST='e0e1e94344ada0010a1843c03cd4fc0e5276d28c5e2770bd86b7361ecc0fe10d'
EPOCH=2019.


def catalog(path):
    ids=set()
    rows=[]
    absent=np.zeros(4,dtype=int)
    unranked=0
    with gzip.open(path,'rt',encoding='ascii') as f:
        columns=[]
        for line in f:
            if line.startswith('line[1] = '):columns=line.split('=',1)[1].split()
            if line.strip()=='<DATA>':break
        names='hip_number ra_deg dec_deg pm_ra pm_dec vmag vi_color'.split()
        indices=[columns.index(name) for name in names]
        for line in f:
            if line.startswith('<'):break
            fields=line.rstrip('\r\n').split('|')
            assert len(fields)==len(columns)+1 and not fields[-1]
            hip,ra,dec,east,north,v,color=(fields[i].strip() for i in indices)
            key=int(hip)
            assert key not in ids
            ids.add(key)
            absent+=[not (ra and dec),not (east and north),not v,not color]
            if not all((ra,dec,east,north,v)):continue
            if not color:unranked+=1
            # A rough red brightness ranking for pattern selection only.
            rank=float(v)-0.8*float(color or 0)
            rows.append((key,float(ra),float(dec),float(east),float(north),rank))
    assert len(ids)==118218
    print('Missing positions, motions, V or V-I (overlapping)',absent.tolist(),
          'using V alone',unranked)
    data=np.asarray(rows)
    assert np.isfinite(data).all()
    return data


def propagate(rows):
    # The catalog RA rate already includes cos(dec). Add a tangent
    # displacement to the unit vector and recover its celestial angles.
    ids,ra,dec,pmra,pmdec,rank=rows.T
    a,b=np.deg2rad(ra),np.deg2rad(dec)
    east,north=np.deg2rad(np.array([pmra,pmdec])*(EPOCH-1991.25)/3600000.)
    r=np.cos(b)-north*np.sin(b)
    x=r*np.cos(a)-east*np.sin(a)
    y=r*np.sin(a)+east*np.cos(a)
    z=np.sin(b)+north*np.cos(b)
    lon=np.rad2deg(np.arctan2(y,x))%360.
    lat=np.rad2deg(np.arctan2(z,np.hypot(x,y)))
    # Check the propagation even near the poles and for the fastest stars.
    sample=np.unique(np.r_[0:len(ids):97,len(ids)-1,np.argsort(east**2+north**2)[-50:],
                            np.argsort(abs(dec))[-50:],np.argsort(np.minimum(ra,360-ra))[:50]])
    ref=SkyCoord(ra[sample]*u.deg,dec[sample]*u.deg,
                 pm_ra_cosdec=pmra[sample]*u.mas/u.yr,pm_dec=pmdec[sample]*u.mas/u.yr,
                 obstime=Time(1991.25,format='jyear',scale='tt'))
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore',category=ErfaWarning,message='.*distance overridden.*')
        at=ref.apply_space_motion(new_obstime=Time(EPOCH,format='jyear',scale='tt'))
    error=at.separation(SkyCoord(lon[sample]*u.deg,lat[sample]*u.deg)).mas
    print('Proper motion checks',len(sample),'max mas',error.max())
    assert error.max()<1
    return np.column_stack((ids,lon,lat,rank))


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('table',type=Path)
    arg.add_argument('output',type=Path)
    arg.add_argument('--fetch',action='store_true')
    a=arg.parse_args()
    verified(a.table,DIGEST,SOURCE,a.fetch)
    data=propagate(catalog(a.table))
    print('Missing coordinates, proper motion or magnitude',118218-len(data))
    a.output.mkdir()
    witness=data[:,0]%5==0
    for name,use in [('index',~witness),('check',witness)]:
        path=a.output/(name+'.csv')
        with path.open('x') as out:
            print('id,ra,dec,mag',file=out)
            for key,ra,dec,rank in data[use]:
                print(f'{int(key)},{ra:.9f},{dec:.9f},{rank:.4f}',file=out)
        print(name,int(use.sum()),path.stat().st_size,sha(path))
    assert sha(a.table)==DIGEST


if __name__=='__main__':main()
