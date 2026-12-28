"""Compile a padded log-radiance field into an error-bounded, random-access atlas.

Input order [probe, roughness, elevation, azimuth, RGB]. No camera or scene IDs.
Each lookup remains one bilinear fetch. The indirection is a compiled rectangle.
"""
from pathlib import Path
from functools import lru_cache
from collections import Counter
import time,json
import numpy as np
from PIL import Image

@lru_cache(None)
def weights(n,m,wrap):
    p=(np.arange(m)+.5)*n/m-.5
    i=np.floor(p).astype(int)
    return (np.stack([i,i+1])%n if wrap else np.clip([i,i+1],0,n-1)), (p-i).astype('f')

def resize(a,h,w):
    for axis,size in ((1,w),(0,h)):
        if size==a.shape[axis]:continue
        (i,j),t=weights(a.shape[axis],size,axis==1)
        t=t.reshape((1,-1,1) if axis else (-1,1,1))
        a=a.take(i,axis=axis)*(1-t)+a.take(j,axis=axis)*t
    return a

def fit(src,sy,sx):
    # Back-project the residual instead of box filtering twice at runtime.
    h,w,_=src.shape
    if sx==sy==1:return src
    def reduce(a):return a.reshape(h//sy,sy,w//sx,sx,3).mean((1,3))
    reduced=reduce(src)
    for _ in range(2):
        reduced+=reduce(src-resize(reduced,h,w))
    return np.clip(np.rint(reduced),0,255)

def error(src,tile):
    # The difference is bilinear between consecutive knots of the two grids.
    # The extremum is at a corner. Odd decimations share the original knots.
    h,w=src.shape[:2]
    y,x=tile.shape[:2]
    dims=[(h,w)]
    if w//x%2==0:dims.append((h,x))
    if h//y%2==0:dims+=[(y,k) for _,k in dims]
    peak=0
    for height,width in dims:
        d=np.abs(resize(src,height,width)-resize(tile,height,width))
        if (height,width)==(h,w):mean=float(d.mean())
        peak=max(peak,float(d.max()))
    return mean,peak

def pack(tiles,limit=4096):
    # Sort tall tiles first. Minimise actual allocated RGB texels, including margins.
    keys=sorted(tiles,key=lambda k:tiles[k].shape[:2],reverse=True)
    first=max(a.shape[1]+2 for a in tiles.values())
    best=None
    for width in range(first,limit+1,8):
        shelves=[];coords={};bottom=used=0
        for k in keys:
            h,w=tiles[k].shape[:2]
            row=next((r for r in shelves if r[1]>=h and r[2]+w+2<=width),None)
            if row is None:
                row=[bottom,h,0];shelves.append(row);bottom+=h
            coords[k]=[row[2]+1,row[0],w,h]
            row[2]+=w+2
            used=max(used,row[2])
        cost=(used*bottom,abs(used-bottom))
        if bottom<=limit and (not best or cost<best[0]):best=cost,used,bottom,coords
    if not best:raise ValueError('No radiance layout fits the texture limit')
    _,width,height,coords=best
    atlas=np.zeros((height,width,3),'u1')
    for k,(x,y,w,h) in coords.items():
        atlas[y:y+h,x-1:x+w+1]=np.pad(tiles[k],((0,0),(1,1),(0,0)),mode='wrap')
    return atlas,coords

def compile_field(field,max_mean=.50,max_peak=8,benchmark=False):
    n,levels,h,w,c=field.shape
    if c!=3 or field.dtype!=np.uint8 or min(field.shape)<1:raise ValueError('Expected nonempty RGB8 layers')
    scales=sorted([(y,x) for y in (1,2,3,4) for x in (1,2,3,4) if not h%y and not w%x],
                  key=lambda s:(s[0]*s[1],-abs(s[0]-s[1])),reverse=True)
    chosen={};valid={};links={};stats=[]
    for key in np.ndindex(n,levels):
        src=field[key].astype('f')
        valid[key]=set()
        for scale in scales:
            tile=fit(src,*scale)
            mean,peak=error(src,tile)
            if mean<=max_mean and peak<=max_peak:
                valid[key].add(scale)
                if key not in chosen:chosen[key]=tile
                if not benchmark:break
    # Within one probe, share nearly equivalent GGX lobes. Check against the
    # original for every edge. Never allow transitive approximation errors.
    tiles={}
    for p in range(n):
        keys=[(p,b) for b in range(levels)]
        possible={}
        for k in keys:
            tile=chosen[k]
            possible[k]={}
            for j in keys:
                if chosen[j].size<tile.size:continue
                src=field[j].astype('f')
                mean,peak=error(src,tile)
                if mean<=max_mean and peak<=max_peak:possible[k][j]=(mean,peak)
        missing=set(keys)
        while missing:
            def merit(k):
                saved=sum(chosen[j].size for j in possible[k] if j in missing)-chosen[k].size
                return saved,-sum(score[0] for score in possible[k].values())
            k=max((i for i in keys if i in missing),key=merit)
            tiles[k]=chosen[k]
            for j,score in possible[k].items():
                if j in missing:
                    links[j]=k;stats.append(score);missing.remove(j)
    atlas,coords=pack(tiles)
    rects=[coords[links[k]] for k in np.ndindex(n,levels)]
    info=dict(version=1,shape=[n,levels,h,w],size=list(atlas.shape[1::-1]),rects=rects,
              limits=[max_mean,max_peak],max_mean=max(a for a,b in stats),peak=max(b for a,b in stats),
              mean=sum(a for a,b in stats)/len(stats),unique=len(tiles),
              histogram=dict(Counter(f'{w}x{h}' for x,y,w,h in rects)),
              direct_bytes=n*levels*h*(w+2)*3,atlas_bytes=atlas.size,rect_bytes=16*n*levels)
    if benchmark:
        # Strong control: best resolution per roughness shared across all probes.
        common=[set.intersection(*(valid[p,b] for p in range(n))) for b in range(levels)]
        uniform={k:min(common[k[1]],key=lambda s:(h//s[0])*(w//s[1]+2)) for k in np.ndindex(n,levels)}
        control={k:fit(field[k].astype('f'),*s) for k,s in uniform.items()}
        info['band_control_bytes']=pack(control)[0].size
        info['band_control_raw']=sum(a.size for a in control.values())
        info['adaptive_raw']=sum(a.size for a in tiles.values())
    return atlas,info

def bake(root,benchmark=False):
    start=time.perf_counter()
    cfg=json.loads((root/'lighting.json').read_text())
    w,h,l=cfg['width'],cfg['height'],cfg['levels']
    field=np.array(Image.open(root/'field.png'))
    src=field.reshape(len(cfg['probes']),h,l,w+2,3).transpose(0,2,1,3,4)[:,:,:,1:-1]
    atlas,info=compile_field(src,benchmark=benchmark)
    Image.fromarray(atlas).save(root/'radiance.png')
    decoded=np.array(Image.open(root/'radiance.png'))
    assert np.array_equal(decoded,atlas)
    for key,(x,y,a,b) in zip(np.ndindex(src.shape[:2]),info['rects']):
        tile=decoded[y:y+b,x:x+a]
        assert np.array_equal(decoded[y:y+b,x-1:x+a+1],np.pad(tile,((0,0),(1,1),(0,0)),mode='wrap'))
        mean,peak=error(src[key].astype('f'),tile.astype('f'))
        assert mean<=info['limits'][0] and peak<=info['limits'][1]
    info.update(png_bytes=(root/'radiance.png').stat().st_size,seconds=round(time.perf_counter()-start,3))
    (root/'radiance.json').write_text(json.dumps(info))
    print({k:v for k,v in info.items() if k!='rects'},flush=True)
    return info
if __name__=='__main__':bake(Path('out'),True)
