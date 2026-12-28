"""Isolated rate/distortion trial. The runtime never consumes the candidate by default."""
from pathlib import Path
import json,time
from PIL import Image
import numpy as np

def restore(src,w,h):
    """Bilinear reconstruction with periodic azimuth, clamped elevation."""
    for axis,size in ((0,h),(1,w)):
        count=src.shape[axis]
        p=(np.arange(size)+.5)*count/size-.5
        i=np.floor(p).astype(int)
        t=(p-i).reshape((-1,1,1) if axis==0 else (1,-1,1))
        mode='clip' if axis==0 else 'wrap'
        src=src.take(i,axis=axis,mode=mode)*(1-t)+src.take(i+1,axis=axis,mode=mode)*t
    return np.rint(src).astype('u1')

def experiment(root):
    meta=json.loads((root/'lighting.json').read_text())
    w,h,l=meta['width'],meta['height'],meta['levels']
    n=len(meta['probes'])
    field=np.asarray(Image.open(root/'field.png'))
    original=field.reshape(n,h,l,w+2,3).transpose(0,2,1,3,4)[:,:,:,1:-1]
    decoded=np.empty_like(original)
    result={}
    for name in ('half','adaptive'):
        start=time.perf_counter()
        payload=bytearray()
        factors=[]
        for key in np.ndindex(n,l):
            full=original[key]
            for scale in ((2,) if name=='half' else (8,4,2,1)):
                if w%scale or h%scale:continue
                small=np.rint(full.reshape(h//scale,scale,w//scale,scale,3).mean((1,3))).astype('u1')
                recon=restore(small,w,h)
                diff=abs(recon.astype('i')-full)
                # Bound local errors in the actual quantised log radiance domain.
                if name=='half' or (diff.max()<=8 and diff.mean()<=.50):
                    payload.append(scale)
                    payload.extend(small.tobytes())
                    decoded[key]=recon
                    factors.append(scale)
                    break
        assert len(factors)==n*l
        elapsed=time.perf_counter()-start
        delta=abs(decoded.astype('i')-original)
        import zlib
        result[name]=dict(raw_bytes=len(payload),deflate_bytes=len(zlib.compress(payload,9)),
            raw_baseline=original.size,deflate_baseline=len(zlib.compress(original.tobytes(),9)),
            build_seconds=round(elapsed,4),max_code_error=int(delta.max()),mean_code_error=float(delta.mean()),
            scale_counts={str(k):factors.count(k) for k in sorted(set(factors))})
        padded=np.pad(decoded,[(0,0),(0,0),(0,0),(1,1),(0,0)],mode='wrap')
        Image.fromarray(padded.transpose(0,2,1,3,4).reshape(field.shape)).save(root/('trial-'+name+'.png'))
    (root/'angular.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':experiment(Path('out'))
