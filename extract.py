"""Read the supported Blender graph, and trace the surface visible in every probe direction.
No camera positions or reference images are inputs to this module."""
import bpy as B, numpy as np,json,math
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector
out=Path('out')
scene=B.context.scene
import sys
sys.path.insert(0,str(Path.cwd()))
from materials import principled,source
materials={}
for mat in B.data.materials:
    if 'slot' not in mat:continue
    bs=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    base=source(bs.inputs['Base Color']) if bs else None
    if bs and not base and source(next(n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output).inputs[0])==bs:
        q=principled(mat)
        materials[int(mat['slot'])]=dict(tile=0,gain=0,offset=0,gamma=0,emit=0,rough=q['rough'],
            F0=((q['ior']-1)/(q['ior']+1))**2,height=0,principled=q)
        continue
    if base and base.type=='TEX_IMAGE':
        q=principled(mat)
        ior=q['ior']
        materials[int(mat['slot'])]=dict(tile=q['tile'],gain=0,offset=0,srgb=q['srgb'],gamma=0,emit=0,
            rmTile=q['rmTile'],normalTile=q['normalTile'],rough=bs.inputs['Roughness'].default_value,
            F0=((ior-1)/(ior+1))**2*2*bs.inputs['Specular IOR Level'].default_value,height=0)
        continue
    def one(kind,optional=False):
        items=[n for n in mat.node_tree.nodes if n.type==kind]
        if not items and optional:return None
        assert len(items)==1,(mat.name,kind)
        return items[0]
    tex=one('TEX_IMAGE');bs=one('BSDF_PRINCIPLED');em=one('EMISSION',True)
    fac=one('MATH',True);gamma=one('GAMMA',True);bump=one('BUMP',True)
    if fac:assert fac.operation=='MULTIPLY_ADD'
    assert bool(fac)!=bool(gamma)
    surface=one('OUTPUT_MATERIAL').inputs[0].links[0].from_node
    assert surface==(em or bs)
    for key in ('Specular IOR Level','Roughness','IOR','Metallic'):
        assert not bs.inputs[key].is_linked
    assert bs.inputs['Metallic'].default_value==0
    ior=bs.inputs['IOR'].default_value
    f0=((ior-1)/(ior+1))**2*2*bs.inputs['Specular IOR Level'].default_value
    materials[int(mat['slot'])]=dict(
        tile=int(tex.image.name[1:-4]),gain=fac.inputs[1].default_value if fac else 0,
        offset=fac.inputs[2].default_value if fac else 0,gamma=gamma.inputs[1].default_value if gamma else 0,
        emit=em.inputs[1].default_value if em else 0,rough=bs.inputs['Roughness'].default_value,
        F0=f0,height=bump.inputs['Strength'].default_value*bump.inputs['Distance'].default_value if bump else 0)
materials=[materials[i] for i in range(len(materials))]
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
    else:raise ValueError('Unsupported lamp '+l.type)
assert len(sun)==1
V=np.fromfile(out/'mesh','<f4').reshape(-1,14);F=np.fromfile(out/'index','<u4').reshape(-1,3)
xyz=V[:,:3].copy()
bvh=BVHTree.FromPolygons(xyz.tolist(),F.tolist(),all_triangles=True)
# Approximate a path length once for absorbing solids. Trace against the
# material's own triangles so furniture behind it cannot affect absorption.
for i,m in enumerate(materials):
    q=m.get('principled')
    if not q or not any(q['absorption']):continue
    triangles=F[V[F[:,0],13]==i]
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
shadow=[]
for o in scene.objects:
    if o.type=='MESH' and not o.hide_render:
        shadow.extend([o.visible_shadow]*json.loads((out/'geometry.json').read_text())[o.name])
assert len(shadow)==len(F)
np.asarray(shadow,'u1').tofile(out/'casters')
lo=xyz.min(axis=0);hi=xyz.max(axis=0);extent=hi-lo
centres=[]
def distances(p):
    d=[]
    for direction in np.r_[np.eye(3),-np.eye(3)]:
        t=bvh.ray_cast(Vector(p),Vector(direction))[-1]
        if t is None:return
        d.append(t)
    return np.array(d)
# Sample enclosed walkable volumes on a regular XY lattice.
cells=np.ceil(extent[:2]/2.25).astype(int)
for y in range(cells[1]):
    for x in range(cells[0]):
        p=lo+extent*[(x+.5)/cells[0],0,.49]
        p[1]=float(lo[1])+2.2*(y+.5)
        d=distances(p)
        if d is None or d.min()<.23 or d[5]<.25*extent[2] or d[2]<.26*extent[2]:continue
        # Estimate the room envelope above furniture, keeping a continuous blend at portals.
        top=p.copy();top[2]+=.69*d[2]
        t=distances(top)
        if t is not None:
            for j in [0,1,3,4]:d[j]=t[j]
        centres.append(dict(p=p.tolist(),lo=(p-d[3:]).tolist(),hi=(p+d[:3]).tolist()))
assert 0<len(centres)<=24,len(centres)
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
    ids.append([h[2] if h[2] is not None else -1 for h in hits])
    dist.append([h[3] if h[3] is not None else 1e4 for h in hits])
np.savez(out/'hits.npz',directions=dirs.astype('f'),ids=np.array(ids,'i'),distance=np.array(dist,'f'))
config=dict(materials=materials,area=area,sun=sun[0],probes=centres,width=W,height=H)
(out/'scene.json').write_text(json.dumps(config,indent=2))
print('Probes',len(centres),'hits',np.sum(np.array(ids)>=0),'lights',len(area),flush=True)
