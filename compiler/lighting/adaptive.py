"""Compile an exact sparse scalar field. No scene, surface or camera IDs."""
from pathlib import Path
import json,time
import numpy as np
from PIL import Image

def tiles(image,n):
    h,w=image.shape
    padded=np.pad(image,1,mode='edge')
    return np.lib.stride_tricks.sliding_window_view(padded,(n+2,n+2))[::n,::n]

def place(ids,count,stride,across,capacity):
    # Keep tile coordinates within the input precision range whenever possible.
    # Earlier float exponents preserve more fractional bits in the bilinear taps.
    y,x=np.indices(ids.shape)
    bounds=[]
    for axis in (x,y):
        origin=axis*(stride-2)
        limit=np.maximum(64,2**(1+np.floor(np.log2(np.maximum(origin,1))).astype('i')))
        m=np.full(count,2**30)
        np.minimum.at(m,ids,limit//stride)
        bounds.append(m)
    xmax,ymax=bounds
    slots=np.empty((count,2),'i')
    free=np.ones((capacity,across),bool)
    for i in np.lexsort((xmax,ymax)):
        right=min(across,xmax[i])
        top=min(capacity,ymax[i])
        # Latest usable column leaves the smaller coordinates for tighter bounds.
        col=free[:top,:right].any(0).nonzero()[0]
        if not len(col):return None
        a=col[-1];b=free[:,a].argmax()
        free[b,a]=False
        slots[i]=a,b
    return slots

def compact(image):
    h,w=image.shape
    layout=dict(block=0,width=w,height=h)
    best=image
    trials=[]
    for n in (16,8,32):
        if h%n or w%n:continue
        blocks=tiles(image,n)
        rows,cols=blocks.shape[:2]
        # The apron participates in identity, including all four corners.
        unique={}
        ids=np.fromiter((unique.setdefault(block.tobytes(),len(unique))
                        for row in blocks for block in row),dtype=np.int32).reshape(rows,cols)
        stride=n+2
        count=len(unique)
        for width in (1024,2048,512,256,4096):
            across=min(254,width//stride)
            down=(count+across-1)//across
            if width<cols*2 or down>256:continue
            height=1<<(rows+down*stride-1).bit_length()
            if height>4096:continue
            trials.append([n,count,width,height])
            if width*height>=best.size:continue
            capacity=min(256,(height-rows)//stride)
            slots=place(ids,count,stride,across,capacity)
            if slots is None:continue
            atlas=np.zeros((height,width),'u1')
            atlas[-rows:,:2*cols]=slots[ids].reshape(rows,cols*2)
            target=atlas[:capacity*stride,:across*stride].reshape(capacity,stride,across,stride).swapaxes(1,2)
            target[slots[:,1],slots[:,0]]=np.frombuffer(b''.join(unique),'u1').reshape(count,stride,stride)
            header=atlas[-rows:,:2*cols:2]
            for value in (0,255):
                code=unique.get(bytes([value])*stride**2)
                if code is not None:header[ids==code]=254+int(value==255)
            best=atlas
            layout=dict(block=n,width=w,height=h,unique=count)
    return best,layout,trials

def check(image,atlas,layout):
    n=layout['block']
    if not n:
        assert np.array_equal(image,atlas)
        return
    rows,cols=np.array(image.shape)//n
    stride=n+2
    blocks=tiles(image,n)
    offsets=atlas[-rows:,:2*cols].reshape(rows,cols,2).astype('i')
    pages=np.lib.stride_tricks.sliding_window_view(atlas[:-rows],(stride,stride))
    for row,xy in zip(blocks,offsets):
        ordinary=xy[:,0]<254
        coords=xy[ordinary]*stride
        assert np.array_equal(row[ordinary],pages[coords[:,1],coords[:,0]])
        assert np.all(row[~ordinary]==(xy[~ordinary,0,None,None]-254)*255)

def bake_visibility(out):
    report={}
    for suffix in ('','-small'):
        source=out/f'sun{suffix}.png'
        dest=out/f'visibility{suffix}.png'
        start=time.perf_counter()
        image=np.asarray(Image.open(source))
        atlas,layout,trials=compact(image)
        Image.fromarray(atlas).save(dest,compress_level=9)
        seconds=time.perf_counter()-start
        check(image,np.asarray(Image.open(dest)),layout)
        report[str(image.shape[0])]=dict(layout,atlas=list(atlas.shape[::-1]),dense_bytes=image.size,
            packed_bytes=atlas.size,dense_png=source.stat().st_size,packed_png=dest.stat().st_size,
            seconds=round(seconds,4),candidates=trials)
    (out/'visibility.json').write_text(json.dumps(report,indent=2))
    return report
if __name__=='__main__':
    for size,item in bake_visibility(Path('out')).items():print(size,item)
