"""Bound overlap over complete calibrated TESS science arrays, including pixel edges."""
import argparse
from itertools import combinations
from pathlib import Path

from astropy.io import fits
import numpy as np
from scipy.spatial import cKDTree

from tess import inventory,science
from tess_solve import CHECK,inside,projection,sha


def vectors(w,pix):
    ra,dec=np.deg2rad(w.all_pix2world(pix+[44.,0.],0).T)
    return np.column_stack((np.cos(ra)*np.cos(dec),np.sin(ra)*np.cos(dec),np.sin(dec)))


class Field:
    def __init__(self,row,header,catalog):
        self.label=f"{row['sector']}-{row['detector']}"
        science(header)
        w=self.w=projection(header)
        assert list(w.wcs.ctype)==['RA---TAN-SIP','DEC--TAN-SIP']
        self.ids=set(inside(w,catalog)[0])
        assert len(self.ids)>=8
        # FITS pixel coordinates, including the outer half pixel. Bound
        # every entry of the SIP Jacobian with the triangle inequality.
        r=np.abs(np.array([[44.5,.5],[2092.5,2048.5]])-w.sip.crpix).max(axis=0)
        jac=np.eye(2)
        for k,p in enumerate((w.sip.a,w.sip.b)):
            for i,j in np.ndindex(p.shape):
                if i:jac[k,0]+=i*abs(p[i,j])*r[0]**(i-1)*r[1]**j
                if j:jac[k,1]+=j*abs(p[i,j])*r[0]**i*r[1]**(j-1)
        # Gnomonic inversion is normalization of a vector of length >=1.
        # The chord distance is at most the tangent displacement in radians.
        self.slope=np.deg2rad(np.linalg.norm(w.pixel_scale_matrix,ord=2))*np.linalg.norm(jac,ord=2)
        self.center=vectors(w,np.array([[1023.5,1023.5]]))[0]
        pts,radius=self.cover(16)
        self.radius=np.linalg.norm(pts-self.center,axis=1).max()+radius

    def cover(self,n):
        xy=(np.arange(n)+.5)*(2048/n)-.5
        grid=np.stack(np.meshgrid(xy,xy),axis=2).reshape(-1,2)
        return vectors(self.w,grid),self.slope*(np.sqrt(2)*1024/n)+1e-10


def separate(a,b):
    if np.linalg.norm(a.center-b.center)>a.radius+b.radius:return True
    for n in (32,128,512):
        x,r=a.cover(n)
        y,s=b.cover(n)
        distance=cKDTree(y).query(x,distance_upper_bound=r+s+1e-10)[0]
        if np.all(distance>r+s):return True
    return False


def controls():
    # Keep one tangent plane, change just CRPIX. Field centers in this
    # plane are exactly 0, 2047.75, 2048 and 2080 pixels apart.
    def synthetic(drop,coefficient=0.):
        h=fits.Header()
        for i,k in enumerate('ABCD'):
            h['SCCS'+k]=45+512*i
            h['SCCE'+k]=556+512*i
        h['SCIROWS'],h['SCIROWE']=1,2048
        h['CTYPE1'],h['CTYPE2']='RA---TAN-SIP','DEC--TAN-SIP'
        h['CRPIX1'],h['CRPIX2']=1068.5-drop,1024.5
        h['CRVAL1'],h['CRVAL2']=359.98,89.0
        h['CD1_1'],h['CD2_2']=-.001,.001
        h['A_ORDER'],h['B_ORDER']=3,3
        h['A_0_2'],h['B_2_0']=coefficient,0.
        w=projection(h)
        # Explicit FITS pixel coordinates, zero-based array origin.
        positions=np.array([[x,y] for x in [44.25,99.,700.,1732.,2090.75] for y in [12.,485.,2046.]])
        stars=w.all_pix2world(positions,0)
        ids,pixels=inside(w,stars)
        assert np.array_equal(ids,np.arange(len(stars)))
        np.testing.assert_allclose(pixels,positions-[44.,0.],rtol=0.,atol=1e-6)
        return Field(dict(sector=0,detector='synthetic'),h,stars)
    a=synthetic(0.)
    assert not separate(a,a)
    assert not separate(a,synthetic(2047.75))
    assert not separate(a,synthetic(2048.))
    assert separate(a,synthetic(2080.))
    # Shift the right half's corner back by ~42 px, leaving its
    # center unchanged. A comparison of centers alone misses contact.
    assert not separate(a,synthetic(2080.,-4e-5))
    print('Zero-based offset, polar wrap, overlap, touching edges, real gap and curved corner passed')


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('raw',type=Path)
    arg.add_argument('catalog',type=Path)
    arg.add_argument('--spaced',action='store_true')
    arg.add_argument('--reserved',action='store_true')
    a=arg.parse_args()
    assert sha(a.catalog)==CHECK
    table=np.loadtxt(a.catalog,delimiter=',',skiprows=1)[:,1:3]
    unavailable=[]
    def fields(reserved=False,spaced=False):
        for row in inventory(a.raw,reserved,False,spaced,unavailable=unavailable):
            if not row['quality']:
                yield Field(row,fits.getheader(a.raw/row['name'],1),table)
    controls()
    earlier=list(fields())
    if a.spaced:
        if a.reserved:earlier.extend(fields(reserved=True))
        current=list(fields(spaced=True))
    elif a.reserved:
        current=list(fields(reserved=True))
    else:
        current,earlier=earlier,[]
    expected=16+20*a.spaced+24*a.reserved
    assert len(current)+len(earlier)+len(unavailable)==expected
    pairs=list(combinations(current,2))+[(x,y) for x in current for y in earlier]
    missing=0
    for x,y in pairs:
        count=len(x.ids&y.ids)
        if count or not separate(x,y):
            print(x.label,y.label,'unproved separation · shared HIP stars',count,flush=True)
            missing+=1
    print(len(current),'fields',len(earlier),'prior fields',len(pairs)-missing,'of',len(pairs),'pairs separated')
    assert not unavailable,('No eligible cadence',unavailable)
    assert missing==0


if __name__=='__main__':main()
