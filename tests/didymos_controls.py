"""Plant a TPV field and verify that the target never contributes to its reference fit."""
from astropy.io.fits import Header
from astropy.time import Time
from astropy.wcs import WCS
import numpy as np

from didymos_positions import assess, measure, self_test, uncertainties


def control():
    h=Header()
    for k,v in dict(CTYPE1='RA---TPV',CTYPE2='DEC--TPV',CRVAL1=342.,CRVAL2=-20.,
                    RADESYS='ICRS',CRPIX1=513.,CRPIX2=513.,CD1_1=-.389/3600,
                    CD2_2=.389/3600,CD1_2=0.,CD2_1=0.,PV1_1=1.,PV2_1=1.,PV1_4=.02,
                    PV2_4=.01,GAIN=1.,RDNOISE=8.,SATURATE=149625.,MAXLIN=126000.).items():
        h[k]=v
    err,mask,_=uncertainties(np.array([-16.,0.,36.,126000.,np.nan]),h)
    np.testing.assert_array_equal(err[:3],[8.,8.,10.])
    np.testing.assert_array_equal(mask,[False,False,False,True,True])
    for key in ('RDNOISE','GAIN','SATURATE','MAXLIN'):
        try:
            uncertainties(np.zeros(4),{**h,key:0})
        except ValueError:
            continue
        raise AssertionError(key)
    w=WCS(h)
    xy=np.array([(i,j) for i in np.linspace(66,946,6) for j in np.linspace(65,941,4)])
    target=np.array([505.8,498.3])
    catalog=np.zeros((len(xy),11))
    catalog[:,:2]=w.all_pix2world(xy,0)
    catalog[:,10]=14.
    predicted=np.zeros((1,8))
    predicted[0,1:3]=w.all_pix2world([target],0)[0]
    predicted[0,6:]=.003
    times=Time(['2022-07-31T20:36:17.980'])
    alt={name:predicted for name in ('mpc','geo','mjd','header')}
    sky=(catalog,np.ones(len(xy),bool),times,alt)
    base=np.full((1024,1024),340.)
    def star(z,p):
        x,y=p
        i,j=round(x),round(y)
        yy,xx=np.mgrid[j-10:j+11,i-10:i+11]
        z[yy,xx]+=2600*np.exp(-((xx-x)**2+(yy-y)**2)/7.)
    for p in xy:
        star(base,p)
    def trial(move,hot=False):
        z=base.copy()
        star(z,target+[move,0])
        if hot:
            z[498,506]=h['MAXLIN']
        a,_=measure(1,h,z,sky,0,None)
        return a,[k for _,k in assess(a)]
    a,fail=trial(0)
    assert a['controls']['count']==24 and not fail
    b,fail=trial(2.2)
    assert a['controls']==b['controls'] and fail==['identity']
    c,fail=trial(0,True)
    assert a['controls']==c['controls'] and fail==['target mask']
    print('TPV, noise, 24 controls, displaced and nonlinear targets passed')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    self_test()
    control()
