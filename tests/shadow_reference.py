"""blender -b -t 2 -P tests/shadow_reference.py -- previous current
Both inputs are output directories of shadow_rays.cjs using the same jobs.
"""
from pathlib import Path
import bpy,json,sys
import numpy as np
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests'))
from shadow_mesh import build

def reference(tree,rows,meta):
    cell=meta['cell']
    origin=Vector(meta['origin'])
    distances=np.full(len(rows),-1.,'f')
    for i,x in enumerate(rows):
        p=origin+Vector(x[:3])*cell+Vector(x[3:6])*.001
        d=origin+Vector(x[6:9])*cell-p
        hit=tree.ray_cast(p,d.normalized(),max(0.,d.length-.001))
        if hit[2] is not None:distances[i]=hit[3]
    return distances

def score(a,h):
    block=a[:,9]>0
    hit=h>=0
    return dict(errors=int((block!=hit).sum()),leaks=int((~block&hit).sum()),
                missedWithin12cm=int((~block&hit&(h<.12)).sum()),falseShadow=int((block&~hit).sum()))

before,after=[Path(v).resolve() for v in sys.argv[sys.argv.index('--')+1:]]
results={}
for name,src in [('Casa','atrium/scene.blend'),('Aurea','aurea/salon.blend')]:
    bpy.ops.wm.open_mainfile(filepath=str(root/'examples'/src))
    tree,n=build()
    meta=json.loads((before/(name+'.meta')).read_text())
    assert meta==json.loads((after/(name+'.meta')).read_text())
    a,b=[np.fromfile(folder/(name+'.f64'),'<f8').reshape(-1,10) for folder in (before,after)]
    assert np.array_equal(a[:,:9],b[:,:9]) and len(a)==sum(meta['counts'])
    h=reference(tree,a,meta)
    item=results[name]=dict(triangles=n)
    k=sum(meta['counts'][:2])
    for group,sl in [('editedLight',slice(0,k)),('otherLights',slice(k,None)),('all',slice(None))]:
        item[group]=dict(rays=len(h[sl]),previous=score(a[sl],h[sl]),current=score(b[sl],h[sl]))
    assert item['all']['current']['errors']<item['all']['previous']['errors']
    print(name,item['all'],flush=True)
(after/'visibility.json').write_text(json.dumps(results,indent=2)+'\n')
