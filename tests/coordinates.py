"""Preserve detector coordinates through Blood geometry, checked with NumPy and wcslib."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile
import warnings

import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS

warnings.filterwarnings("ignore", category=FITSFixedWarning, message=".*(datfix|obsfix).*")
TOLERANCE = 1e-10
INVERSE = 1e-6


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fixture(path, mode):
    y,x = np.indices((67,83))
    values = (y*83+x-350).astype("float32")
    h = fits.Header()
    suffix = "-SIP" if mode == "sip" else ""
    h.update(CTYPE1="RA---TAN"+suffix, CTYPE2="DEC--TAN"+suffix, CUNIT1="deg", CUNIT2="deg",
             CRVAL1=359.9999, CRVAL2=-52.625, CRPIX1=79.21875, CRPIX2=1.0625,
             TRIMSEC="[4:77,8:63]", FILTER="B", RADESYS="ICRS", EQUINOX=2000.0,
             BUNIT="adu", OBJECT="Synthetic", EXPTIME=72.5)
    if mode in ("cd", "sip"):
        h.update(CD1_1=-0.000387125, CD1_2=0.000021, CD2_1=0.0000195, CD2_2=0.0002345678123)
    else:
        h.update(CDELT1=-0.000387125, CDELT2=0.0002345678123)
        if mode == "pc":
            h.update(PC1_1=0.98, PC1_2=-0.015, PC2_1=0.015, PC2_2=0.99)
        if mode == "legacy":
            h.update(CROTA1=359.0, CROTA2=359.0)
    if mode == "sip":
        h.update(A_ORDER=3, B_ORDER=4, A_1_1=3.12e-6, A_2_0=-2.73e-6,
                 A_1_2=7.13e-9, B_0_4=1.24e-11, B_3_0=3.12e-9, B_0_2=1.27e-5,
                 AP_ORDER=3, BP_ORDER=4, AP_1_1=-3.12e-6, AP_2_0=2.73e-6,
                 AP_1_2=-7.13e-9, BP_0_4=-1.24e-11, BP_3_0=-3.12e-9, BP_0_2=-1.27e-5)
    fits.writeto(path,values,h)


def delta(a,b):
    # Compare longitude across the zero meridian.
    d = a-b
    d[...,0] -= 360*np.rint(d[...,0]/360)
    return float(np.max(np.abs(d)))


def trial(cli, folder, path, mode, first, left, top, width, height, full):
    before = digest(path)
    with fits.open(path) as hdus:
        hdu = hdus[1 if path.suffix==".fz" else 0]
        header = hdu.header.copy()
        sky = WCS(header)
        original = hdu.data[top:top+height,left:left+width]
        assert original.shape == (height,width)
        total,max_angle,max_inverse,points = 0,0.,0.,0
        # The pixel-index raster is a completely separate oracle for orientation.
        transforms = {"":lambda v:v, "rotate=90":lambda v:np.rot90(v,-1),
                      "rotate=180":lambda v:np.rot90(v,2), "rotate=270":lambda v:np.rot90(v),
                      "mirror":np.fliplr, "flip":np.flipud}
        if full:
            transforms = {"":transforms[""]}
        for turn,transform in transforms.items():
            dest=folder/"out.fit"
            args=[cli,"process",path,dest,first]
            if turn:
                args.append(turn)
            subprocess.run(args,check=True)
            out=fits.getdata(dest,memmap=True)
            np.testing.assert_array_equal(out,transform(original))
            del out
            result=fits.getheader(dest)
            assert "TRIMSEC" not in result and "CROTA2" not in result
            for key in ["BUNIT","EXPTIME","FILTER","OBJECT","DATE-OBS","MJD-OBS","OBSGEO-X","OBSGEO-Y","OBSGEO-Z","RADESYS","EQUINOX"]:
                if key in header:
                    assert result[key]==header[key], key
            world=WCS(result)
            rows,cols=transform(original).shape
            def coords(n):
                return np.unique(np.linspace(0,n-1,9,dtype=int))
            x,y = np.meshgrid(coords(cols),coords(rows))
            pixels=np.column_stack([x.ravel(),y.ravel()])
            # Broadcasted row / column numbers avoid allocating full 61 MP float grids.
            px = np.broadcast_to(np.arange(width),original.shape)
            py = np.broadcast_to(np.arange(height)[:,None],original.shape)
            ref=np.column_stack([transform(px)[y,x].ravel()+left,transform(py)[y,x].ravel()+top])
            target=sky.all_pix2world(ref,0)
            diff=delta(target,world.all_pix2world(pixels,0))
            assert diff<=TOLERANCE, (mode,turn,diff)
            inv=world.all_world2pix(target,0,tolerance=1e-10,maxiter=30)
            error=float(np.max(np.abs(inv-pixels)))
            assert error<=INVERSE, (mode,turn,error)
            if sky.sip:
                # The approximate stored inverse has its own powers. wcslib's
                # all_world2pix iterates the forward map, so test AP/BP separately.
                src=sky.sip.foc2pix(sky.sip.pix2foc(ref.astype(float),0),0)-ref
                dst=world.sip.foc2pix(world.sip.pix2foc(pixels.astype(float),0),0)-pixels
                # A detector rotation maps a residual vector by the same basis.
                dy=transform(py)
                dx=transform(px)
                basis=np.array([[dx[0,1]-dx[0,0],dy[0,1]-dy[0,0]],
                                [dx[1,0]-dx[0,0],dy[1,0]-dy[0,0]]])
                np.testing.assert_allclose(dst,src@basis.T,rtol=0,atol=1e-9)
            sample=17
            check=subprocess.check_output([cli,"sky",dest,*map(str,pixels[sample])],text=True)
            calc=np.fromstring(check.splitlines()[1],sep=",")
            assert calc.shape==(2,)
            err=delta(target[sample],calc)
            assert err<=TOLERANCE,(mode,turn,err)
            total+=rows*cols
            points+=len(pixels)
            max_angle=max(max_angle,diff,err)
            max_inverse=max(max_inverse,error)
            dest.unlink()
    assert digest(path)==before
    print(mode, "samples",total,"positions",points,"max degrees",max_angle,"max pixels",max_inverse)


def registered(cli,folder,first,second,method,alignment="--align",turn=""):
    """Astropy oracle for an untouched light grid or a 2x drizzle grid."""
    reference=first
    if turn:
        first=folder/"oriented.fit"
        subprocess.run([cli,"process",reference,first,turn],check=True)
        second=first
    h=fits.getheader(first)
    target=folder/"registered.fit"
    subprocess.run([cli,"stack",method,target,alignment,first,second],check=True)
    result=fits.getheader(target)
    assert result["BMGRID"]=="PROCESSED" and not set(("DATE-OBS","EXPTIME","BAYERPAT")) & set(result)
    scale=2 if method=="drizzle" else 1
    assert (result["NAXIS1"],result["NAXIS2"])==(scale*h["NAXIS1"],scale*h["NAXIS2"])
    u,v=np.meshgrid(np.linspace(0,result["NAXIS1"]-1,31),np.linspace(0,result["NAXIS2"]-1,31))
    points=np.column_stack((u.ravel(),v.ravel()))
    original=(points+0.5)/scale-0.5
    source=WCS(h,naxis=2)
    dest=WCS(result,naxis=2)
    sky=source.all_pix2world(original,0)
    angle=delta(sky,dest.all_pix2world(points,0))
    inverse=np.max(np.abs(points-dest.all_world2pix(sky,0,tolerance=1e-10,maxiter=100)))
    assert angle<1e-10 and inverse<1e-6,(angle,inverse)
    if "AP_ORDER" in h:
        for key in ("AP_1_1","BP_0_2","A_2_0","B_0_4"):
            if key not in h:
                continue
            order=sum(map(int,key.split("_")[1:]))
            np.testing.assert_allclose(result[key],h[key]*scale**(1-order),rtol=1e-12)
    if "BMRMS" in h:
        assert result["BMRMS"]==h["BMRMS"]
        for k in ("BMLRMS","BMVRMS"):
            assert result[k]==h[k]*scale
    print("Registered",method,alignment,turn or "native",len(points),"sky",angle,"inverse",inverse,
          "sha256",digest(target))
    target.unlink()
    if turn:
        first.unlink()


def registration_controls(cli,folder):
    image=folder/"solved.fits"
    pixels,h=fits.getdata(folder/"sip.fits",header=True)
    pixels[:]=0
    y,x=np.indices(pixels.shape)
    for k,(u,v) in enumerate([(7,8),(70,10),(25,23),(33,49),(67,32),(72,62),(15,41),(46,17),(54,50)]):
        pixels+=(25+k)*np.exp(-((x-u)**2+(y-v)**2)/3.2)
    h.update(BMLRMS=0.25,BMVRMS=0.125,BMRMS=0.003)
    fits.writeto(image,pixels,h)
    for turn in ("","mirror","flip","rotate=270","rotate=90","rotate=180"):
        registered(cli,folder,image,image,"drizzle",turn=turn)
    for method,alignment in [("mean","--subpixel"),("sigma","--similarity"),
                              ("median","--correlation"),("weighted","--align")]:
        registered(cli,folder,image,image,method,alignment)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("cli",type=Path)
    parser.add_argument("--m51",type=Path)
    parser.add_argument("--lco",type=Path)
    parser.add_argument("--teide",type=Path)
    a=parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    cli=a.cli.resolve(strict=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for mode in ("cd","pc","scale","legacy","sip"):
            path=folder/(mode+".fits")
            fixture(path,mode)
            for op in ("crop=4,9,70,51","cropbottom=4,7,70,51","trimsec=1,2,3,3"):
                trial(cli,folder,path,mode+" "+op,op,4,9,70,51,False)
        registration_controls(cli,folder)
        if a.m51:
            path=next(a.m51.rglob("Light0001.fits"))
            registered(cli,folder,path,next(a.m51.rglob("Light0041.fits")),"mean")
            trial(cli,folder,path,"M51","crop=111,239,2789,1600",111,239,2789,1600,False)
        if a.lco:
            trial(cli,folder,a.lco/"100499186.fits.fz","NGC1365","trimsec=24,0,0,0",24,34,9552,6388,True)
        if a.teide:
            trial(cli,folder,a.teide/"94554074.fits.fz","M101","trimsec",0,0,9576,6388,True)


if __name__=="__main__":
    main()
