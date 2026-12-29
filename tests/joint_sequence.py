"""Verify anchored multi-exposure registration from a public pair table."""
import argparse
import csv
import io
from pathlib import Path
import subprocess

from astropy.io import fits
import numpy as np

import field
import joint_optics
import omega
import star_field


def report(cli,method,images,success=True):
    p=subprocess.run([cli,'registration',method,*images],capture_output=True,timeout=90)
    if not success:
        assert p.returncode and not p.stdout and p.stderr
        return p.stderr.decode()
    if p.returncode:
        raise RuntimeError(p.stderr.decode().splitlines()[0])
    rows=list(csv.DictReader(io.StringIO(p.stdout.decode())))
    assert rows and all(None not in row.values() and None not in row for row in rows)
    return rows


def project(points,index):
    # Reference (0) has an exact identity map. The last light (2) has
    # less than 45% horizontal overlap with it, but ample overlap with 1.
    theta,offset,d=[(0,0,0),(.04,152,.6),(-.052,307,1.0),(.09,76,-.8),
                    (-.08,224,.8)][index]
    r=np.array([[np.cos(theta),np.sin(theta)],[-np.sin(theta),np.cos(theta)]])
    x,y=((points-256)/512).T
    return ((points-256)@r+256-[offset,0]
            +d*np.column_stack((1.5*x*x+2*x*y-.8*y*y,1.1*x*x-1.6*x*y+1.6*y*y)))


def synthetic(work):
    rng=np.random.default_rng(12847)
    # Jittered isolated points in a larger world. No edge stars are
    # repeated in a second position on the same exposure.
    y,x=np.mgrid[-4:37,-4:58]
    points=np.column_stack((x.ravel(),y.ravel()))*16+rng.uniform(-3,3,(x.size,2))
    peak=rng.uniform(60,125,len(points))
    images=[]
    for i in range(5):
        path=work/f'light-{i}.fit'
        data=star_field.draw(project(points,i),peak,rng)
        fits.writeto(path,data)
        path.chmod(0o400)
        images.append(path)
    return images


def design(points):
    x,y=points.T
    return np.column_stack((field.design(points),x**3,x*x*y,x*y*y,y**3))


def coeff(row):
    return np.array([[float(row[k+s]) for k in 'uv'] for s in
                     ('0','x','y','xx','xy','yy','xxx','xxy','xyy','yyy')])


def dense_solution(rows,n,degree,width,height):
    # Solve the explicitly stacked, rectangular problem, without forming
    # normal equations or using one detector fit as another's seed.
    terms=min(degree,6)
    size=np.array([width,height],float)
    def basis(point):
        return field.design(np.atleast_2d(point)/size)[:,:terms]
    fit=[r for r in rows if r['role']=='fit']
    m=np.zeros((len(fit),(n-1)*terms))
    y=np.zeros((len(fit),2))
    for k,r in enumerate(fit):
        i,j=int(r['first'])-1,int(r['second'])-1
        p,q=([float(r[key]) for key in names] for names in ('xy','uv'))
        if i:
            m[k,(i-1)*terms:i*terms]=-basis(p)
        else:
            y[k]=p
        m[k,(j-1)*terms:j*terms]=basis(q)
    result,_,rank,_=np.linalg.lstsq(m,y,rcond=None)
    assert rank==m.shape[1]
    fits_by_frame=[[] for _ in range(n)]
    def anchor(i,p):
        if not i:return p
        return (basis(p)@result[(i-1)*terms:i*terms])[0]
    for r in rows:
        i,j=int(r['first'])-1,int(r['second'])-1
        p,q=(np.array([float(r[key]) for key in names]) for names in ('xy','uv'))
        fit=r['role']=='fit'
        fits_by_frame[i].append((anchor(j,q),p,fit))
        fits_by_frame[j].append((anchor(i,p),q,fit))
    models=[]
    for group in fits_by_frame[1:]:
        xy=np.array([r[0] for r in group])
        uv=np.array([r[1] for r in group])
        use=np.array([r[2] for r in group])
        features=design(xy/size)[:,:degree]
        fit,_,rank,_=np.linalg.lstsq(features[use],uv[use],rcond=None)
        assert rank==degree
        error=np.linalg.norm(features@fit-uv,axis=1)
        models.append((fit,error[use],error[~use]))
    return models


def evaluate(cli,paths,shape=(512,512),truth=None):
    before=[omega.sha(p) for p in paths]
    summary=report(cli,'joint-field',paths)
    links=report(cli,'joint-pairs',paths)
    n=len(paths)
    assert len(summary)==n and summary[0]['status']=='reference'
    tracks={}
    edges={}
    for row in links:
        i,j=int(row['first']),int(row['second'])
        assert 1<=i<j<=n and row['role'] in ('fit','check')
        star=tracks.setdefault(row['track'],dict(role=row['role']))
        assert star['role']==row['role']
        for k,pos in ((i,'xy'),(j,'uv')):
            xy=tuple(map(float,[row[t] for t in pos]))
            assert star.setdefault(k,xy)==xy
        edges.setdefault((i,j),[]).append(row['role'])
    assert len(edges)<=3*n
    assert all(e.count('fit')>=24 and e.count('check')>=8 for e in edges.values())
    assert len({r['model'] for r in summary[1:]})==1
    selected=summary[1]['model']
    terms={'affine':3,'quadratic':6,'cubic':10}[selected.removeprefix('optical-')]
    width,height=shape
    affine=dense_solution(links,n,3,width,height)
    solved=dense_solution(links,n,terms,width,height)
    def pooled(data):
        return omega.rms(np.concatenate([m[2] for m in data]))
    if selected.startswith('optical-'):
        assert terms in (6,10)
        candidate=joint_optics.solution(links,n,terms,width,height,design)
        assert pooled(candidate)<pooled(solved)
        solved=candidate
        if terms==10:
            old=pooled(joint_optics.solution(links,n,6,width,height,design,False))
            assert pooled(solved)<.95*old and pooled(solved)+.001<old
    for lower in [k for k in (3,6) if k<terms]:
        old=pooled(affine if lower==3 else dense_solution(links,n,lower,width,height))
        assert pooled(solved)<.95*old and pooled(solved)+.001<old
    grid=np.stack(np.meshgrid(np.linspace(0,width-1,13),np.linspace(0,height-1,13)),axis=-1).reshape(-1,2)
    for i,row in enumerate(summary[1:],1):
        assert int(row['light'])==i+1
        assert int(row['links'])==sum(i+1 in edge for edge in edges)
        assert row['status']==('linked' if int(row['depth'])>1 else 'matched')
        c=coeff(row)
        assert not c[terms:].any()
        model,training,checks=solved[i-1]
        assert int(row['matched'])==len(training)+len(checks)
        assert int(row['checks'])==len(checks)
        for key,v in (('fit_rms_px',training),('check_rms_px',checks),('linear_check_px',affine[i-1][2])):
            np.testing.assert_allclose(float(row[key]),omega.rms(v),rtol=0,atol=1e-7)
        assert omega.rms(training)<=.5 and omega.rms(checks)<=.5
        assert max(training.max(),checks.max())<=1.5
        predicted=design(grid)@c
        independent=design(grid/[width,height])[:,:terms]@model
        np.testing.assert_allclose(predicted,independent,rtol=0,atol=1e-7)
        if truth is not None:
            exact=project(grid,truth[i])
            inside=(exact.min(1)>=0)&(exact.max(1)<=511)
            assert inside.sum()>=40
            distance=np.linalg.norm((predicted-exact)[inside],axis=1)
            print('Light',truth[i],row['status'],row['model'],len(training),len(checks),
                  'max error',float(distance.max()),flush=True)
            assert distance.max()<=.1
    assert before==[omega.sha(p) for p in paths]
    return summary,edges


def controls(cli,out,images):
    rng=np.random.default_rng(12848)
    grid=np.stack(np.meshgrid(np.arange(16,512,24),np.arange(16,512,24)),axis=-1).reshape(-1,2)
    lattice=star_field.draw(grid,np.ones(len(grid))*50,rng,False)
    clump=rng.uniform([18,30],[224,476],(180,2))
    peak=rng.uniform(30,130,len(clump))
    double=star_field.draw(np.vstack([clump,clump+[260.,0.]]),np.tile(peak,2),rng,False)
    first,bridge,last=images[:3]
    for label,frame in [('none',np.zeros_like(lattice)),('size',lattice[:128]),
                        ('grid',lattice),('double',double)]:
        path=out/(label+'.fit')
        fits.writeto(path,frame)
        for mode in ('joint-field','joint-pairs'):
            if label in ('grid','double'):
                report(cli,mode,[path,path,path],False)
            else:
                report(cli,mode,[first,path,last],False)
                report(cli,mode,[path,*images[:3]],False)

    # Two strong but disjoint components. Do not retain a valid-looking
    # table for the first two lights after a late failure.
    xy=rng.uniform(20,490,(480,2))
    peak=rng.uniform(30,130,len(xy))
    unrelated=[]
    for i,offset in enumerate([0,5]):
        path=out/f'other-{i}.fit'
        fits.writeto(path,star_field.draw(xy+offset,peak,rng))
        unrelated.append(path)
    assert report(cli,'star-field',unrelated)[1]['status']=='matched'
    truncated=out/'truncated.fit'
    truncated.write_bytes(first.read_bytes()[:2900])
    for mode in ('joint-field','joint-pairs'):
        for example in ([first],[first,bridge],[*images,truncated]):
            report(cli,mode,example,False)
        error=report(cli,mode,[first,bridge,*unrelated],False)
        assert 'Light 3' in error,error
    # Exercise the bounded (>6) neighbor selection with an RGB green
    # signal, unusable red and blue planes and distinct noisy exposures.
    rgb=[]
    for k,i in enumerate((0,1,2,4,3,1,2,4)):
        pixels=fits.getdata(images[i])
        noise=rng.normal(0,.01,pixels.shape).astype('f4')
        path=out/f'rgb-{k}.fit'
        fits.writeto(path,np.stack([np.zeros_like(noise),pixels+noise,noise]))
        rgb.append(path)
    summary,edges=evaluate(cli,rgb,truth=(0,1,2,4,3,1,2,4))
    assert len(edges)>len(rgb) and int(summary[2]['depth'])==2
    assert all(i==1 or j-i<=2 for i,j in edges)
    assert report(cli,'joint-field',rgb)==summary


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('out',type=Path)
    a=arg.parse_args()
    cli=a.cli.resolve(strict=True)
    a.out.mkdir()
    images=synthetic(a.out)
    direct=report(cli,'star-field',images[:3])
    print('Direct',[(r['status'],r['matched']) for r in direct],flush=True)
    assert [r['status'] for r in direct]==['reference','matched','unmatched']
    for order in [(0,1,2),(0,2,1),(0,1,2,3,4),(0,4,3,2,1)]:
        summary,edges=evaluate(cli,[images[i] for i in order],truth=order)
        assert int(summary[order.index(2)]['depth'])==2
        if len(order)>3:
            assert len(edges)>=len(order)
    controls(cli,a.out,images)
    print('Joint overlap, reverse order, loops, bounded RGB and fail-closed controls passed')


if __name__=='__main__':
    main()
