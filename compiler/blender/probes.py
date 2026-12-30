"""Extract lights and trace visibility from the spatial lattice."""
import math,json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def trace(scene,out,materials,settings):
    area=[];sun=[]
    for o in scene.objects:
        if o.type!='LIGHT' or o.hide_render:continue
        l=o.data;m=np.array(o.matrix_world);p=m[:3,3];power=np.array(l.color)*l.energy
        if l.type=='AREA':
            assert l.shape in ('SQUARE','RECTANGLE')
            h=l.size_y if l.shape=='RECTANGLE' else l.size
            area.append(dict(p=p.tolist(),u=(m[:3,0]*l.size/2).tolist(),v=(m[:3,1]*h/2).tolist(),
                             normal=(-m[:3,2]).tolist(),radiance=(power/(np.pi*l.size*h)).tolist()))
        elif l.type=='SUN':
            sun.append(dict(L=m[:3,2].tolist(),energy=power.tolist(),angle=l.angle))
        elif l.type not in ('POINT','SPOT'):raise ValueError('Unsupported lamp '+l.type)
    if len(sun)>1:raise ValueError('At most one directional source')
    if not sun:sun.append(dict(L=[0,0,1],energy=[0]*3,angle=0))
    V=np.fromfile(out/'mesh','<f4').reshape(-1,14);F=np.fromfile(out/'index','<u4').reshape(-1,3)
    xyz=V[:,:3].copy()
    # Ray indices retain their original offsets when the auxiliary page is absent.
    visible=np.flatnonzero((np.fromfile(out/'casters','u1')&2)==0)
    bvh=BVHTree.FromPolygons(xyz.tolist(),F[visible].tolist(),all_triangles=True)
    # Approximate a path length once for absorbing solids. Trace against the
    # material's own triangles so unrelated geometry cannot affect absorption.
    for i,m in enumerate(materials):
        q=m.get('principled')
        if not q or not any(q['absorption']):continue
        triangles=F[visible[V[F[visible,0],13]==i]]
        if not len(triangles):continue
        solid=BVHTree.FromPolygons(xyz.tolist(),triangles.tolist(),all_triangles=True)
        distances=[]
        for face in triangles[::max(1,len(triangles)//512)]:
            a,b,c=map(Vector,xyz[face])
            inward=(c-a).cross(b-a).normalized()
            if not inward.length:continue
            hit=solid.ray_cast((a+b+c)/3+inward*.00001,inward)[-1]
            if hit is not None:distances.append(hit)
        if not distances:raise ValueError('Absorption needs a closed volume')
        q['thickness']=float(np.median(distances))

    lo=xyz.min(0).astype(float);hi=xyz.max(0).astype(float)
    extent=np.maximum(hi-lo,.01)
    grid=settings.get('grid',[max(1,min(4,math.ceil(d/3))) for d in extent[:2]])
    if len(grid)!=2 or min(grid)<1 or grid[0]*grid[1]>24:raise ValueError('Invalid probe grid')
    centres=[]
    for y in range(grid[1]):
        for x in range(grid[0]):
            p=lo+extent*[(x+.5)/grid[0],(y+.5)/grid[1],settings.get('height',.53)]
            limits=[]
            for direction in np.r_[np.eye(3),-np.eye(3)]:
                hit=bvh.ray_cast(Vector(p),Vector(direction))[-1]
                limits.append(hit if hit and hit>.25 else None)
            low=[p[j]-limits[3+j] if limits[3+j] else lo[j]-.01 for j in range(3)]
            high=[p[j]+limits[j] if limits[j] else hi[j]+.01 for j in range(3)]
            centres.append(dict(p=p.tolist(),lo=low,hi=high))
    if 'positions' in settings:
        centres=settings['positions'] or centres[:1]
    W,H=192,96
    theta=(np.arange(W)+.5)*2*np.pi/W-np.pi
    phi=(np.arange(H)+.5)*np.pi/H-np.pi/2
    u,v=np.meshgrid(theta,phi)
    dirs=np.stack([np.cos(u)*np.cos(v),np.sin(u)*np.cos(v),np.sin(v)],axis=-1).reshape(-1,3)
    directions=list(map(Vector,dirs))
    ids=[];dist=[]
    for item in centres:
        org=Vector(item['p'])
        hits=[bvh.ray_cast(org,r) for r in directions]
        ids.append([visible[h[2]] if h[2] is not None else -1 for h in hits])
        dist.append([h[3] if h[3] is not None else 1e4 for h in hits])
    np.savez(out/'hits.npz',directions=dirs.astype('f'),ids=np.array(ids,'i'),distance=np.array(dist,'f'))
    config=dict(ambient=settings.get("ambient",[0,0,0]),materials=materials,area=area,sun=sun[0],probes=centres,width=W,height=H)
    if 'positions' in settings:config['customCount']=len(settings['positions'])
    (out/'scene.json').write_text(json.dumps(config,indent=2))
    print('Probes',len(centres),'hits',np.sum(np.array(ids)>=0),'lights',len(area),flush=True)
