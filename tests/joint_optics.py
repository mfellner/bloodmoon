"""Independent rectangular solve and implicit camera inverse for Joint stars."""
import numpy as np


def quadratic(z):
    x,y=z.T
    return np.column_stack((x*x,x*y,y*y))


def pose(rows,n,scale,origin):
    # Rebuild the design from the measured links, without normal
    # equations, a Schur complement or Blood's block preconditioner.
    train=[r for r in rows if r['role']=='fit']
    ix,iy=(np.array([int(r[key])-1 for r in train]) for key in ('first','second'))
    x,y=((np.array([[float(r[k]) for k in keys] for r in train])-origin)/scale
         for keys in ('xy','uv'))
    left,right=quadratic(x),quadratic(y)
    def basis(u,v):
        b=np.zeros((len(ix),3*(n-1)))
        for k in range(1,n):
            b[:,3*k-3:3*k]=(np.where((ix==k)[:,None],np.c_[np.ones(len(ix)),u],0)
                             -np.where((iy==k)[:,None],np.c_[np.ones(len(ix)),v],0))
        return b

    sol,_,rank,_=np.linalg.lstsq(basis(x,y),-np.where((ix==0)[:,None],x,0),rcond=None)
    assert rank==3*(n-1)
    mat=np.vstack([np.eye(3,2,k=-1)[None,:,:],sol.reshape(n-1,3,2)])
    lens=np.zeros((3,2))
    for _ in range(24):
        u=x+left@lens
        v=y+right@lens
        delta=(np.einsum('ij,ijk->ik',np.c_[np.ones(len(ix)),u],mat[ix])
               -np.einsum('ij,ijk->ik',np.c_[np.ones(len(ix)),v],mat[iy]))
        err=np.linalg.norm(delta,axis=1)
        sigma=max(np.median(err)/np.sqrt(2*np.log(2)),1e-10)
        weights=np.repeat(1/np.sqrt(1+(err/(2.385*sigma))**2),2)
        common=(np.einsum('ik,ilj->ijkl',left,mat[ix,1:])
                -np.einsum('ik,ilj->ijkl',right,mat[iy,1:]))
        J=np.column_stack([np.kron(basis(u,v),np.eye(2)),common.reshape(-1,6)])
        assert np.linalg.matrix_rank(J)==J.shape[1]
        A=np.vstack([J*weights[:,None],np.eye(J.shape[1])[-6:]*.08])
        B=-np.r_[delta.ravel()*weights,lens.ravel()*.08]
        step=np.linalg.lstsq(A,B,rcond=None)[0]
        mat[1:]+=step[:-6].reshape(-1,3,2)
        lens+=step[-6:].reshape(3,2)
        if np.max(np.abs(step))<=1e-10:
            return mat,lens
    raise AssertionError('Camera fit did not converge')


def rectified(u,lens):
    return u+quadratic(u)@lens


def distort(target,lens):
    # Invert with Newton steps and an analytic Jacobian.
    z=target.copy()
    for _ in range(12):
        x,y=z.T
        deriv=np.stack((2*x[:,None]*lens[0]+y[:,None]*lens[1],
                        x[:,None]*lens[1]+2*y[:,None]*lens[2]),axis=-1)
        delta=rectified(z,lens)-target
        z-=np.linalg.solve(deriv+np.eye(2),delta[...,None])[:,:,0]
        if np.max(np.abs(delta))<1e-13:break
    np.testing.assert_allclose(rectified(z,lens),target,rtol=0,atol=1e-12)
    return z


def solution(rows,n,degree,width,height,design,selected=True):
    size=np.array([width,height],float)
    scale=max(size)*.5
    origin=(size-1)/2.
    mat,lens=pose(rows,n,scale,origin)

    def transfer(z,k,reverse):
        r=rectified((z-origin)/scale,lens)
        if reverse:
            target=(r-mat[k,0])@np.linalg.inv(mat[k,1:])
        else:
            target=r@mat[k,1:]+mat[k,0]
        return distort(target,lens)*scale+origin

    def grid(count):
        return np.stack(np.meshgrid(*[np.linspace(0,d-1,count) for d in size]),axis=-1).reshape(-1,2)

    sampling=grid(21)
    test=grid(25)
    def fit(k,reverse):
        positions=transfer(sampling,k,reverse)
        c,_,rank,_=np.linalg.lstsq(design(sampling/size)[:,:degree],positions,rcond=None)
        assert rank==degree
        if selected:
            delta=design(test/size)[:,:degree]@c-transfer(test,k,reverse)
            assert np.max(np.linalg.norm(delta,axis=1))<=.1
        return c

    forward=[None]+[fit(k,False) for k in range(1,n)]
    reverse=[None]+[fit(k,True) for k in range(1,n)]
    totals=[[[],[]] for _ in range(n)]
    def at(m,z):
        return z if m is None else (design(z[None,:]/size)[:,:degree]@m)[0]
    for r in rows:
        i,j=(int(r[key])-1 for key in ('first','second'))
        x,y=(np.array([float(r[k]) for k in names]) for names in ('xy','uv'))
        u,v=at(forward[i],x),at(forward[j],y)
        check=int(r['role']=='check')
        if i:totals[i][check].append(np.linalg.norm(at(reverse[i],v)-x))
        totals[j][check].append(np.linalg.norm(at(reverse[j],u)-y))
    return [(reverse[k],np.array(train),np.array(held))
            for k,(train,held) in enumerate(totals[1:],1)]
