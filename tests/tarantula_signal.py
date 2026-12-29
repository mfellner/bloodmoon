"""Known signals on unmodified structured emission. Keep every planned cell."""
import numpy as np
from scipy.ndimage import minimum_filter

from dslr_quality import flux, fwhm
from tarantula_noise import mad, quadrants


def signals(z,err,dq):
    h,w = z.shape
    supported = minimum_filter((dq==0)&(err>0),size=9,mode='constant',cval=0)
    supported[:20] = supported[-20:] = False
    supported[:,:20] = supported[:,-20:] = False
    v,u = np.mgrid[-18:19,-18:19]
    out = z.copy()
    rows = []
    for j in range(8):
        for i in range(8):
            left,right = i*w//8,(i+1)*w//8
            top,bottom = j*h//8,(j+1)*h//8
            ys,xs = np.nonzero(supported[top:bottom,left:right])
            assert len(xs)>0,('missing support',j,i)
            xs += left
            ys += top
            dist = (xs-(left+right-1)/2)**2+(ys-(top+bottom-1)/2)**2
            k = np.argmin(dist)
            x,y = int(xs[k]),int(ys[k])
            box = np.s_[y-18:y+19,x-18:x+19]
            clean = (err[box]>0)&(dq[box]==0)
            peak = float(np.median(err[box][clean]))*100.
            index = 8*j+i
            dx,dy = (index%4-1.5)/4,((index//4)%4-1.5)/4
            width = 2.2+2*(x+dx)/(w-1)
            sigma = width/np.sqrt(8*np.log(2))
            out[box] += peak*np.exp(-((u-dx)**2+(v-dy)**2)/(2*sigma**2))
            rows.append(dict(x=x+dx,y=y+dy,quadrant=2*(j//4)+i//4,peak=peak,width=width,
                             flags=int(np.count_nonzero(dq[box]))))
    xy = np.array([[p['x'],p['y']] for p in rows])
    assert np.min(np.max(np.abs(xy[:,None]-xy[None,:]),axis=2)+np.eye(64)*1000)>=37
    return out,rows


def summary(values,stat):
    v = np.array(values)
    rng = np.random.default_rng(109152)
    draw = rng.integers(len(v),size=(2000,len(v)))
    return dict(n=len(v),estimate=float(stat(v)),mad=mad(v),
                interval=np.percentile(stat(v[draw],axis=1),[2.5,97.5]).tolist())


def differential(before,after,rows):
    data = {k:after[k].astype('f8')-before[k] for k in before}
    for p in rows:
        center = np.array([p['x'],p['y']])
        aperture = {k:float(flux(image[None],center)[0]) for k,image in data.items()}
        reference = aperture['input']
        assert reference>0
        p['signal'] = reference
        p['linear_bias'] = aperture['denoise']/reference-1
        p['recovered'] = aperture['stars']/reference
        p['background'] = aperture['starless']/reference
        for layer in ('starmask','range'):
            p[layer+'_aperture'] = aperture[layer]
            p[layer+'_center'] = float(data[layer][round(center[1]),round(center[0])])
        for layer in ('input','denoise'):
            width = fwhm(data[layer],center)
            p[layer+'_fwhm'] = float(width) if np.isfinite(width) else None
        if p['input_fwhm'] and p['denoise_fwhm']:
            p['width_ratio'] = p['denoise_fwhm']/p['input_fwhm']
    def summarize(items):
        valid = [p for p in items if 'width_ratio' in p]
        out = dict(n=len(items),missing_width=len(items)-len(valid))
        for key in ('linear_bias','recovered','background','starmask_center','range_center','width_ratio'):
            measured = [p[key] for p in items if key in p]
            out[key] = summary(measured,np.mean if key=='linear_bias' else np.median) if measured else None
        return out
    return dict(all=summarize(rows),quadrants=[summarize([p for p in rows if p['quadrant']==i])
                                               for i in range(4)],positions=rows)


def patches(z,err,dq):
    # Independent quadrants. Keep the patch coordinates fixed for both
    # processors. Only DQ and ERR decide which individual sites are valid.
    valid = (dq==0)&(err>0)
    result = []
    for part in quadrants(z):
        ranked = []
        for y in range(part[0].start,part[0].stop-15,16):
            for x in range(part[1].start,part[1].stop-15,16):
                region = np.s_[y:y+16,x:x+16]
                ok = valid[region]
                if ok.sum()<192:
                    continue
                values = []
                for block in quadrants(ok):
                    if ok[block].sum()<32:
                        break
                    values.append(np.median(z[region][block][ok[block]]))
                if len(values)==4:
                    ranked.append((float(np.ptp(values)/np.median(err[region][ok])),y,x))
        ranked.sort()
        n = len(ranked)//4
        assert n>0
        result.append(dict(candidates=len(ranked),low=ranked[:n],high=ranked[-n:]))
    return valid,result


def background(frame,err,dq):
    z = frame['input']
    valid,groups = patches(z,err,dq)
    y0,x0 = np.mgrid[:16,:16]
    basis = np.stack((np.ones_like(x0),x0-7.5,y0-7.5),axis=-1)
    def region(patches):
        values = {k:[] for k in ('input','denoise','stars','starmask','range','err')}
        for _,y,x in patches:
            s = np.s_[y:y+16,x:x+16]
            ok = valid[s]
            design = basis[ok]
            values['err'].append(err[s][ok])
            for layer in ('input','denoise','stars','starmask','range'):
                samples = frame[layer][s][ok].astype('f8')
                if layer in ('input','denoise'):
                    samples -= design@np.linalg.lstsq(design,samples,rcond=None)[0]
                values[layer].append(samples)
        def rms(x):
            return float(np.mean(x*x)**.5)
        v = {k:np.concatenate(rows) for k,rows in values.items()}
        ratio = [rms(b)/rms(a) for a,b in zip(values['input'],values['denoise'],strict=True)]
        return dict(patches=len(patches),sites=len(v['input']),median_err=float(np.median(v['err'])),
                    structure=np.percentile([p[0] for p in patches],[0,50,100]).tolist(),
                    input=rms(v['input']),denoise=rms(v['denoise']),patch_ratios=summary(ratio,np.median),
                    stars_rms=rms(v['stars']),mean_abs_stars=float(np.mean(np.abs(v['stars']))),
                    mask_fraction={k:float(np.mean(v[k]>.5)) for k in ('starmask','range')})
    out = dict(candidates=[group['candidates'] for group in groups])
    for key in ('low','high'):
        out[key] = dict(all=region([p for g in groups for p in g[key]]),
                        quadrants=[region(g[key]) for g in groups])
    return out
