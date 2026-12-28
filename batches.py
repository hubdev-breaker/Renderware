"""Byte offsets and conservative bounds from the exported Blender primitives."""
import json
from pathlib import Path
import numpy as np
def batches():
    out=Path('out')
    p=np.fromfile(out/'mesh','<f4').reshape(-1,14)[:,:3]
    indices=np.fromfile(out/'index','<u4')
    start=0
    draws=[]
    for name,n in json.loads((out/'geometry.json').read_text()).items():
        q=p[indices[start:start+3*n]]
        centre=(q.max(0)+q.min(0))/2
        radius=float(np.linalg.norm(q-centre,axis=1).max())+.001
        if name=='Cama':
            assert q[:,0].max()<=.55 and q[:,1].max()<=18.93 and q[:,1].min()>14.31
        draws.append([start*4,3*n,*centre.tolist(),radius,name=='Cama'])
        start+=3*n
    assert start==len(indices)
    # Opaque props first. Depth rejection avoids shading covered walls and scenery.
    return sorted(draws,key=lambda draw:draw[5]>=3)
