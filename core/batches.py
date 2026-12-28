"""Conservative bounds and portal half-planes from the exported geometry."""
import json
from pathlib import Path
import numpy as np

def batches():
    out=Path('out')
    p=np.fromfile(out/'mesh','<f4').reshape(-1,14)[:,:3]
    indices=np.fromfile(out/'index','<u4')
    local=set(json.loads((out/'local-draws.json').read_text()))
    portals=json.loads(Path('scene.json').read_text()).get('portals',[])
    start=0
    draws=[]
    for name,n in json.loads((out/'geometry.json').read_text()).items():
        q=p[indices[start:start+3*n]]
        centre=(q.max(0)+q.min(0))/2
        radius=float(np.linalg.norm(q-centre,axis=1).max())+.001
        gate=None
        for rule in portals:
            if name not in rule['group']:continue
            x,y=rule['edge']
            if q[:,1].min()<=y or q[:,0].max()>=x:
                raise ValueError('Invalid portal bounds for '+name)
            # Only cull when the entire bounding box is occluded by the half-plane.
            gate=[x,y,float(q[:,1].max()-y+.001),float(x-q[:,0].max()-.001)]
        draws.append([start*4,3*n,*centre.tolist(),radius,'local' if name in local else gate])
        start+=3*n
    assert start==len(indices)
    return sorted(draws,key=lambda d:(d[6]=='local',d[5]>=3))
