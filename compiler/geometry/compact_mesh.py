"""Pack only exactly representable attributes. Keep vertex and triangle order."""
import json
import numpy as np
from pathlib import Path
from compiler.geometry.batches import batches

def pack(out=Path('out')):
    vertices=np.fromfile(out/'mesh','<f4').reshape(-1,14)
    indices=np.fromfile(out/'index','<u4')
    draws=batches()
    attrs=vertices[:,10:]
    if not np.array_equal(attrs,attrs.astype('u1')):
        raise ValueError('Vertex colour or slot is not an exact byte')
    packed=np.empty((len(vertices),44),'u1')
    packed[:,:40]=vertices[:,:10].copy().view('u1')
    packed[:,40:]=attrs
    # Prefer u16 pages. Reserve 65535 for WebGL fixed-index primitive restart.
    spans=[]
    for offset,count,*_ in draws:
        seq=indices[offset//4:offset//4+count]
        spans.append((int(seq.min()),int(seq.max())))
    small=all(b-a<65535 for a,b in spans)
    compact=np.empty(len(indices),'<u2' if small else '<u4')
    page=0
    for d,(a,b) in zip(draws,spans):
        start=d[0]//4
        if small and not (page<=a and b-page<65535):page=a
        part=slice(start,start+d[1])
        compact[part]=indices[part]-page
        assert np.array_equal(indices[part],compact[part].astype('u4')+page)
        d[0]=start*compact.itemsize
        d.append(page)
    packed.tofile(out/'vertices.bin')
    compact.tofile(out/'elements.bin')
    info=dict(draws=draws,indexSize=compact.itemsize,raw=vertices.nbytes+indices.nbytes,
              packed=packed.nbytes+compact.nbytes)
    (out/'buffers.json').write_text(json.dumps(info))
    return info

if __name__=='__main__':print(pack()['packed'])
