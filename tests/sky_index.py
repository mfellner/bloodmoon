"""Cross-check a portable Blood Moon pattern index without using the solver."""
import argparse
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

import numpy as np


def audit(csv,path):
    raw=path.read_bytes()
    version,n,m=struct.unpack_from('<8sII',raw)
    assert version==b'BMSKY002' and 12<=n<=150000 and 0<m<=n*6
    assert len(raw)==20+24*(n+m)
    assert struct.unpack_from('<I',raw,len(raw)-4)[0]==zlib.crc32(raw[:-4])
    stars=np.frombuffer(raw,'<u4,<f8,<f8,<f4',count=n,offset=16)
    tab=np.loadtxt(csv,skiprows=1,delimiter=',')
    assert len(tab)==len(np.unique(tab[:,0]))==n
    for i,typ in enumerate(['u4','f8','f8','f4']):
        np.testing.assert_array_max_ulp(stars['f'+str(i)].astype('f8'),tab[:,i].astype(typ).astype('f8'),maxulp=1)
    patterns=np.frombuffer(raw,'<u4',count=6*m,offset=16+24*n).reshape(-1,6)
    assert np.all(patterns[:,1:]<n) and np.all(patterns[:,1:]%5!=4)
    assert np.all(np.diff(np.sort(patterns[:,1:],axis=1),axis=1)!=0)
    ra,dec=np.deg2rad(tab[:,1:3].T)
    worst=0.
    # Rotate into the local tangent basis by spherical differences.
    for i in range(0,m,8192):
        sample=patterns[i:i+8192]
        root=sample[:,1:2]
        ids=sample[:,2:]
        da=ra[ids]-ra[root]
        d=dec[ids]
        d0=dec[root]
        den=np.sin(d0)*np.sin(d)+np.cos(d0)*np.cos(d)*np.cos(da)
        assert np.min(den)>.97
        x=np.cos(d)*np.sin(da)/den
        y=(np.cos(d0)*np.sin(d)-np.sin(d0)*np.cos(d)*np.cos(da))/den
        basis=np.stack([x,y],axis=1)
        coeff=np.linalg.solve(basis[:,:,:2],basis[:,:,2:]).transpose(0,2,1).reshape(len(sample),4)
        worst=max(worst,float(np.abs(coeff).max()))
        assert np.abs(coeff).max()<=1.0000001
        assert np.all(coeff[:,0]>=coeff[:,1]-1e-10)
        assert np.all(coeff[:,0]+coeff[:,1]>=coeff[:,2]+coeff[:,3]-1e-10)
        bins=(sample[:,:1]>>np.array([0,7,14,21]))&127
        assert np.max(np.abs(bins+0.5-(coeff+1.)*64))<=.500001
    print(n,'stars',m,'patterns checked, max coefficient',worst)


def exercise(csv,db,cli,source,solved):
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)
        def run(*args,fail=False):
            p=subprocess.run([cli,*args],cwd=root,text=True,capture_output=True,timeout=60)
            assert p.returncode==int(fail),(p.returncode,p.stderr[:150])
            return p.stderr if fail else p.stdout
        catalog=csv.read_bytes()
        index=db.read_bytes()
        data=source.read_bytes()
        expected=solved.read_bytes()
        (root/'stars.csv').write_bytes(catalog)
        (root/'stripped.fit').write_bytes(data)
        run('sky-index','stars.csv','wide.bmsky')
        assert (root/'wide.bmsky').read_bytes()==index
        run('sky-index','stars.csv','wide.bmsky',fail=True)
        run('sky-index','stars.csv','copy.bmsky','--force',fail=True)
        assert not (root/'copy.bmsky').exists()
        (root/'invalid.csv').write_bytes(b'id,ra,dec,mag\n0,370,-91,3\n')
        message=run('sky-index','invalid.csv','copy.bmsky',fail=True)
        assert 'id,ra,dec,mag' in message and not (root/'copy.bmsky').exists(),message
        args=('blind','stripped.fit','wide.bmsky')
        for original in ('stripped.fit','wide.bmsky'):
            alias=root/'alias.fit'
            alias.hardlink_to(root/original)
            run(*args,alias,'--force',fail=True)
            assert alias.stat().st_ino==(root/original).stat().st_ino
            alias.unlink()
        (root/'bad.bmsky').write_bytes(index[:-2])
        message=run('blind','stripped.fit','bad.bmsky','result.fit',fail=True)
        assert 'sky index' in message and not (root/'result.fit').exists(),message
        run(*args,'discard.jpg',fail=True)
        assert not (root/'discard.jpg').exists()
        report=run(*args,'result.fit')
        assert report.splitlines()[0]=='stars,checks,order,rms_px,check_rms_px'
        assert (root/'result.fit').read_bytes()==expected
        run(*args,'result.fit',fail=True)
        assert (root/'result.fit').read_bytes()==expected
        run('info','result.fit')
        (root/'old.fit').write_bytes(b'old independent export')
        run(*args,'old.fit','--force')
        assert (root/'old.fit').read_bytes()==expected
        assert (root/'wide.bmsky').read_bytes()==index
        assert (root/'stars.csv').read_bytes()==catalog
        assert (root/'stripped.fit').read_bytes()==data
        print('CLI errors, aliases, collisions, retry, independent replacement and reopen passed')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('csv',type=Path)
    arg.add_argument('index',type=Path)
    arg.add_argument('--exercise',nargs=3,type=Path,metavar=('CLI','STRIPPED','EXPECTED'))
    a=arg.parse_args()
    audit(a.csv,a.index)
    if a.exercise:exercise(a.csv,a.index,*(p.resolve() for p in a.exercise))
