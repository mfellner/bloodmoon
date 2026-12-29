"""Exercise explicit FITS image selection, scientific metadata and integrity warnings."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from astropy.io import fits


def create(path):
    rng=np.random.default_rng(283)
    a=rng.normal(-1,15,(579,631)).astype('f4')
    a[40:105,100]=3000.0
    q=rng.integers(0,256,a.shape,dtype='u1')
    e=rng.uniform(3,10,a.shape).astype('f4')
    sci=fits.CompImageHDU(a,name='SCI',compression_type='RICE_1',quantize_method=1,dither_seed=9111)
    sci.header['OBJECT']='Measured field'
    sci.header['FILTER']='V'
    sci.header['EXPTIME']=60.
    sci.header['CRVAL1']=121.51545
    bpm=fits.CompImageHDU(q,name='BPM',compression_type='RICE_1')
    err=fits.CompImageHDU(e,name='ERR',compression_type='RICE_1',quantize_method=1,dither_seed=187)
    cat=fits.BinTableHDU.from_columns([fits.Column(name='FLUX',format='D',array=[1.,2.,3.])],name='CAT')
    fits.HDUList([fits.PrimaryHDU(),sci,cat,bpm,err]).writeto(path)
    # Write checksums directly on compressed tables, not their reconstructed images.
    with fits.open(path,disable_image_compression=True,mode='update') as hdus:
        for x in hdus:x.add_checksum()
    with fits.open(path,disable_image_compression=True) as hdus:
        assert all(x.verify_checksum()==1 and x.verify_datasum()==1 for x in hdus)


def replace(raw,hdu,changes):
    info=hdu.fileinfo()
    h=hdu.header.copy()
    for k,value in changes.items():
        if value is None:del h[k]
        else:h[k]=value
    return raw[:info['hdrLoc']]+h.tostring().encode('ascii')+raw[info['datLoc']:]


def rounding(root,run,raw):
    """Make cancellation expose a separately rounded product on any host."""
    from decimal import Decimal,localcontext
    import struct

    src=root/'rounding.fits.fz'
    src.write_bytes(raw)
    seq=[]
    seed=1
    for _ in range(10000):
        seed=16807*seed%2147483647
        seq.append(float(np.float32(seed/2147483647)))
    checks={}
    with fits.open(src) as f:data=f['SCI'].data.copy()
    # Preserve the heap and all descriptors verbatim. Updating a decoded
    # table can also rewrite empty GZIP fallback descriptors in Astropy.
    buf=bytearray(raw)
    with fits.open(src,disable_image_compression=True) as hdus, localcontext() as ctx:
        ctx.prec=120
        h=hdus['SCI']
        for y in range(3,573,11):
            x=(37*y)%631
            s=float(h.data['ZSCALE'][y])
            z=float(h.data['ZZERO'][y])
            offset=int(seq[(h.header['ZDITHER0']-1+y)%10000]*500)
            d=seq[offset+x]
            k=round((float(data[y,x])-z)/s+d-0.5)
            u=k-d+0.5
            new=-(u*s)
            assert h.header['NAXIS1']==32
            struct.pack_into('>d',buf,h.fileinfo()['datLoc']+32*y+24,new)
            value=Decimal.from_float(u).fma(Decimal.from_float(s),Decimal.from_float(new))
            checks[y,x]=np.float32(float(value))
    src.write_bytes(buf)
    with fits.open(src,disable_image_compression=True,mode='update') as hdus:
        hdus['SCI'].add_checksum()
    assert sum(v!=0 for v in checks.values())>=40
    dest=root/'rounding.fit'
    assert b'PASS' in run('plane',src,'SCI',dest)
    found=fits.getdata(dest)
    for pos,value in checks.items():
        assert found[pos]==value,(pos,found[pos],value)
    print('Single-rounding reconstruction matched',len(checks),'decimal checks')


def trial(cli,root):
    def run(*cmd,expected=0):
        p=subprocess.run([cli,*cmd],cwd=root,capture_output=True,timeout=60)
        assert p.returncode==expected,(cmd[:4],p.returncode,p.stderr[:150])
        return p.stdout+p.stderr
    source=root/'observation.fits.fz'
    create(source)
    raw=source.read_bytes()
    with fits.open(source) as src:
        for k in ('SCI','BPM','ERR'):
            path=root/(k+'.fits')
            assert b'PASS' in run('plane',source,k,path)
            found,h=fits.getdata(path,header=True)
            np.testing.assert_array_equal(found,src[k].data)
            assert h['BMPLANE']==k and h['BMCKSUM']=='PASS'
            assert 'CHECKSUM' not in h and 'DATASUM' not in h
            if k=='SCI':
                assert h['OBJECT']=='Measured field' and h['CRVAL1']==121.51545 and h['FILTER']=='V'
            result=path.read_bytes()
            run('plane',source,k,path,expected=1)
            run('plane',source,k,path,'--force',expected=1)
            assert result==path.read_bytes()
            run('info',path)
            print(k,len(result),sha256(result).hexdigest())
    rounding(root,run,raw)
    # Accepted version 1 is the FITS default. Keep checks valid on the
    # compressed tables. The ordinary image path must still refuse them.
    versioned=root/'versioned.fits.fz'
    versioned.write_bytes(raw)
    with fits.open(versioned,mode='update',disable_image_compression=True) as hdus:
        for i in [1,3,4]:
            hdus[i].header['EXTVER']=1
            hdus[i].add_checksum()
    before=versioned.read_bytes()
    for k in ('SCI','BPM','ERR'):
        dest=root/('versioned-'+k+'.fits')
        assert b'PASS' in run('plane',versioned,k,dest)
        assert dest.read_bytes()==(root/(k+'.fits')).read_bytes()
        assert 'EXTVER' not in fits.getheader(dest)
    run('process',versioned,'ignored.fit',expected=1)
    assert not (root/'ignored.fit').exists()
    assert before==versioned.read_bytes()
    with fits.open(versioned,disable_image_compression=True) as hdus:
        for key in ('SCI','BPM','ERR','CAT'):
            for value in (0,-1,2,1.0,'1','1/2'):
                invalid=root/'bad-version.fz'
                invalid.write_bytes(replace(before,hdus[key],{'EXTVER':value}))
                run('plane',invalid,'SCI','ambiguous.fit',expected=1)
                assert not (root/'ambiguous.fit').exists()
            header=hdus[key].header.copy()
            header.append(('EXTVER',1))
            if key=='CAT':header.append(('EXTVER',1))
            info=hdus[key].fileinfo()
            invalid.write_bytes(before[:info['hdrLoc']]+header.tostring().encode('ascii')+before[info['datLoc']:])
            run('plane',invalid,'ERR','ambiguous.fit',expected=1)
            assert not (root/'ambiguous.fit').exists()
    print('Explicit version 1 identical to omitted versions. Ambiguous extensions refused.')
    # No ambiguous default selection, accidental replacement or auto-scaling.
    run('plane',source,'SCI',source,'--force',expected=1)
    run('process',source,'bad.fit',expected=1)
    for k in ('CAT','0','ALL','ERR,SCI','science'):
        run('plane',source,k,'bad.fit',expected=1)
    run('plane',source,'BPM','bad.png',expected=1)
    assert not (root/'bad.png').exists()
    with fits.open(source,disable_image_compression=True) as h:
        for key in ('SCI','BPM','ERR'):
            for state,changes in [('MISSING',{'CHECKSUM':None,'DATASUM':None}),
                                  ('FAILED',{'DATASUM':'0'}),('FAILED',{'CHECKSUM':'not a checksum'})]:
                path=root/'variant.fits.fz'
                path.write_bytes(replace(raw,h[key],changes))
                dest=root/'variant.fit'
                message=run('plane',path,key,dest)
                assert state.encode() in message and fits.getheader(dest)['BMCKSUM']==state
                if state=='FAILED':assert b'warning' in message.lower()
                np.testing.assert_array_equal(fits.getdata(dest),fits.getdata(root/(key+'.fits')))
                if key=='SCI' and state=='FAILED':
                    (root/'warning.fits.fz').write_bytes(path.read_bytes())
                    (root/'warning.fit').write_bytes(dest.read_bytes())
                dest.unlink()
        for bad in [raw[:-2880],raw+bytes(2880),raw[:h['ERR'].fileinfo()['hdrLoc']],
                    replace(raw,h['ERR'],{'EXTNAME':'SCI'}),
                    replace(raw,h['SCI'],{'ZIMAGE':'T'}),
                    replace(raw,h['ERR'],{'NAXIS4':1}),
                    replace(raw,h['SCI'],{'THEAP':1000}),
                    replace(raw,h['CAT'],{'THEAP':1000}),
                    replace(raw,h['ERR'],{'THEAP':1000}),
                    replace(raw,h['BPM'],{'BMCKSUM':'PASS'}),
                    replace(raw,h['BPM'],{'THEAP':1000}),
                    replace(raw,h['SCI'],{'ZNAXIS4':1}),
                    replace(raw,h['SCI'],{'BMPLANE':'BPM'}),
                    replace(raw,h['CAT'],{'EXTNAME':'UNKNOWN'}),
                    replace(raw,h['CAT'],{'NAXIS1':123456789}),
                    replace(raw,h['BPM'],{'ZNAXIS1':633}),
                    replace(raw,h['ERR'],{'ZBITPIX':32}),
                    replace(raw,h['BPM'],{'BSCALE':2})]:
            (root/'bad.fz').write_bytes(bad)
            run('plane','bad.fz','SCI','bad.fit',expected=1)
            assert not (root/'bad.fit').exists()
    assert source.read_bytes()==raw
    print('Selection, metadata, checksum states, collisions and malformed observations passed')


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('--keep',type=Path)
    a=arg.parse_args()
    if a.keep:
        a.keep.mkdir()
        trial(a.cli.resolve(),a.keep)
    else:
        with tempfile.TemporaryDirectory() as work:trial(a.cli.resolve(),Path(work))


if __name__=='__main__':main()
