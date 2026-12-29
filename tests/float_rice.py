"""Cross-check row-compressed byte masks and dithered photometric FITS with Astropy."""
import argparse
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np
from astropy.io import fits


def create(root,name,data,seed=None):
    kw={} if seed is None else dict(quantize_method=1,dither_seed=seed,quantize_level=16)
    hdu=fits.CompImageHDU(data,compression_type='RICE_1',**kw)
    hdu.header['OBJECT']='Measured field'
    hdu.header['FILTER']='V'
    hdu.header['CRVAL1']=123.125
    hdu.writeto(root/name)
    ref=fits.getdata(root/name)
    if seed is None:
        np.testing.assert_array_equal(ref,data)
    else:
        assert ref.dtype.kind=='f' and ref.dtype.itemsize==4 and not np.array_equal(ref,data)
        assert np.isfinite(ref).all() and ref.min()<0 and ref.max()>1
    return ref.astype('f4')


def cli_test(cli,root):
    def run(*cmd,expected=0):
        r=subprocess.run([cli,*cmd],cwd=root,capture_output=True,timeout=60)
        assert r.returncode==expected,(cmd[:3],r.returncode,r.stderr[:180])
        return r
    def exact(name,ref):
        out,h=fits.getdata(root/name,header=True)
        np.testing.assert_array_equal(out,ref)
        assert h['OBJECT']=='Measured field' and h['FILTER']=='V' and h['CRVAL1']==123.125
        assert h['BITPIX']==-32
        for key in ('TFIELDS','ZIMAGE','ZDITHER0','ZQUANTIZ','ZBITPIX','ZVAL3','ZNAME3','TTYPE2','TFORM4'):
            assert key not in h
    rng=np.random.default_rng(591)
    # Force both the 10,000-element sequence rollover inside a tile and
    # the row-dependent seed wrap. Use negative sky levels and positive spikes.
    refs=[]
    names=[]
    for i,seed in enumerate((1,9999,10000)):
        data=rng.normal(-5.3,12.7,(77,10243)).astype('f4')
        data[::3,::307]=24800.75
        name=f'quantized{i}.fits.fz'
        ref=create(root,name,data,seed)
        before=(root/name).read_bytes()
        run('process',name,f'science{i}.fit')
        exact(f'science{i}.fit',ref)
        assert before==(root/name).read_bytes()
        refs.append(ref)
        names.append(name)
    mask=rng.integers(0,256,(77,10243),dtype='u1')
    mask[:7]=0
    mask[8]=255
    mask[9,::2]=255
    mask[9,1::2]=0
    mask[10]=np.arange(mask.shape[1])%256
    ref=create(root,'mask.fz',mask)
    run('process','mask.fz','mask.fit')
    exact('mask.fit',ref)
    ref=np.mean(refs,axis=0,dtype=np.float64).astype('f4')
    run('stack','mean','stack.fit',*names)
    np.testing.assert_array_equal(fits.getdata(root/'stack.fit'),ref)
    for name in ('initial.fit','restart.fit'):
        run('resume','mean','float.bmresume',name,*names)
        assert (root/name).read_bytes()==(root/'stack.fit').read_bytes()

    # A display-sized high-contrast field for browser and native checks.
    y,x=np.mgrid[:768,:1024]
    field=rng.normal(-11,3,y.shape)
    for i in range(48):
        cx,cy=rng.integers(30,730,2)
        field+=rng.uniform(200,10000)*np.exp(-((x-cx*1.35)**2+(y-cy)**2)/14)
    trial=create(root,'field.fits.fz',field.astype('f4'),322)
    run('process','field.fits.fz','field.fit')
    exact('field.fit',trial)
    # A command-line geometry check also exercises unsigned label values.
    run('info','field.fits.fz')
    run('header','mask.fz')

    def refuse(label,raw):
        (root/'bad.fz').write_bytes(raw)
        run('process','bad.fz','bad.fit',expected=1)
        assert not (root/'bad.fit').exists(),label
        run('stack','mean','bad.fit',names[1],'bad.fz',expected=1)
        assert not (root/'bad.fit').exists(),label

    src=root/names[0]
    with fits.open(src,disable_image_compression=True) as hdus:
        at=hdus[1].fileinfo()['datLoc']
        assert hdus[1].header['NAXIS1']==32
        assert hdus[1].header['TFORM2']=='1PB(0)'
    raw=src.read_bytes()
    # Corrupt each descriptor field in a late row. Do not rely on a
    # premature file-size error to make these controls fail.
    for offset,fmt,val in [(0,'I',0),(4,'I',0),(8,'I',16),(12,'I',1),
                           (16,'d',float('nan')),(16,'d',0),(16,'d',-1),
                           (24,'d',float('inf'))]:
        changed=bytearray(raw)
        struct.pack_into('>'+fmt,changed,at+64*32+offset,val)
        refuse((offset,fmt,val),changed)
    for key,value in [('ZDITHER0',0),('ZDITHER0',10001),('ZDITHER0',None),
                      ('TFORM3','1E'),('ZBITPIX',32),('ZNAME3','OTHER'),
                      ('TTYPE4','ZSCALE'),('ZQUANTIZ','NO_DITHER'),
                      ('ZQUANTIZ','SUBTRACTIVE_DITHER_2'),('TSCAL3',0.5),
                      ('ZBLANK',-2147483648),('BZERO',8),('THEAP',20)]:
        with fits.open(src,disable_image_compression=True) as hdus:
            if value is None:del hdus[1].header[key]
            else:hdus[1].header[key]=value
            # Replacing header cards directly keeps the encoded heap intact.
            changed=hdus[1].header.tostring().encode('ascii')
            previous=hdus[1].fileinfo()['hdrLoc']
            refuse(key,raw[:previous]+changed+raw[at:])
    refuse('short heap',raw[:-2880])
    refuse('trailing HDU',raw+bytes(2880))
    print('Exact unsigned mask and three dithered images, stack and restart. Damaged descriptors and unsupported layouts refused.')


def main():
    if not __debug__:raise RuntimeError('Assertions required')
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('cli',type=Path)
    arg.add_argument('--keep',type=Path)
    a=arg.parse_args()
    if a.keep:
        a.keep.mkdir()
        cli_test(a.cli.resolve(),a.keep)
    else:
        with tempfile.TemporaryDirectory() as work:cli_test(a.cli.resolve(),Path(work))


if __name__=='__main__':main()
