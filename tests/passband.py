"""Independent constrained filter and high-precision coefficient generator."""
import argparse
import re
from pathlib import Path
from functools import lru_cache

import numpy as np


@lru_cache(maxsize=1)
def system():
    k=np.arange(-3,5)
    powers=np.vander(k,3,increasing=True)
    gram=np.sinc(.85*(k[:,None]-k[None,:]))+np.eye(8)/8
    block=np.block([[gram,powers],[powers.T,np.zeros((3,3))]])
    return np.linalg.solve(block,np.eye(11))[:8]


def weights(t):
    x=np.asarray(t,dtype=float).reshape(-1,1)
    target=np.sinc(.85*(x-np.arange(-3,5)))
    target[:,3]+=(1-x[:,0])/8
    target[:,4]+=x[:,0]/8
    rhs=np.column_stack((target,np.ones(len(x)),x,x*x))
    values=rhs@system().T
    values[x[:,0]==0]=np.eye(8)[3]
    values[x[:,0]==1]=np.eye(8)[4]
    return values


def coefficients():
    import mpmath as mp
    mp.mp.dps=75
    k=list(range(-3,5))
    frequency=mp.pi*17/20
    ridge=mp.mpf(1)/8
    gram=mp.matrix(11)
    for i,p in enumerate(k):
        for j,q in enumerate(k):
            gram[i,j]=mp.sinc(frequency*(p-q))+(ridge if i==j else 0)
        for j in range(3):
            gram[i,j+8]=gram[j+8,i]=p**j
    inverse=gram**-1

    def scaled(v,j):
        t=(v+1)/2
        if t==0 or t==1:
            def gradient(p):
                if t==p:
                    return 0
                return (mp.cos(frequency*(t-p))-mp.sinc(frequency*(t-p)))/(t-p)
            deriv=mp.matrix([gradient(p) for p in k]+[0,1,2*t])
            deriv[3]-=ridge
            deriv[4]+=ridge
            return (inverse*deriv)[j]/(1-2*t)
        rhs=mp.matrix([mp.sinc(frequency*(t-p)) for p in k]+[1,t,t*t])
        rhs[3]+=ridge*(1-t)
        rhs[4]+=ridge*t
        return (inverse*rhs)[j]/(t*(1-t))

    # Off-center taps vanish at both ends. Fit their quotient with t(1-t).
    return [np.array([float(v) for v in reversed(mp.chebyfit(
        lambda z:scaled(z,j),[-1,1],16))]) for j in range(3)]


def polynomial(t,coeffs):
    v=2*t-1
    s=t*(1-t)
    a,b,c=[s*np.polynomial.polynomial.polyval(v,p) for p in coeffs]
    h,g,f=[s*np.polynomial.polynomial.polyval(-v,p) for p in coeffs]
    d=1-t-4*a-3*b-2*c+f+2*g+3*h
    e=t+3*a+2*b+c-2*f-3*g-4*h
    return np.column_stack((a,b,c,d,e,f,g,h))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--print',action='store_true',dest='show')
    args=parser.parse_args()
    coeffs=coefficients()
    source=(Path(__file__).resolve().parents[1]/'src/passband.blood').read_text()
    for i,p in enumerate(coeffs):
        for odd in (0,1):
            name='abc'[i]+str(odd)
            row=re.findall(r'let '+name+r'=phase_poly\(x,([^)]+)\)',source)
            assert len(row)==1
            np.testing.assert_array_equal(np.array(row[0].split(','),dtype=float),p[odd::2])
    x=np.linspace(0,1,65537)
    w=polynomial(x,coeffs)
    independent=weights(x)
    print('Maximum coefficient error',np.abs(w-independent).max())
    np.testing.assert_allclose(w,independent,atol=8e-15,rtol=0)
    for degree in range(3):
        err=np.abs(w@(np.arange(-3,5)**degree)-x**degree)
        print('Moment',degree,err.max())
        assert err.max()<3e-15
    np.testing.assert_allclose(w,w[::-1,::-1],atol=3e-15,rtol=0)
    if args.show:
        for i,p in enumerate(coeffs):
            for odd in (0,1):
                print('abc'[i]+str(odd),' '.join(str(v) for v in p[odd::2]))
    print('Midpoint',w[len(w)//2])


if __name__=='__main__':
    main()
