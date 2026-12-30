"""Apply a visor edit file to Blender's in-memory scene only."""
import json,math
from pathlib import Path

def read(path,title):
    data=json.loads(Path(path).read_text())
    if type(data.get('version'))!=int or data.get('version') not in (1,2) or data.get('scene')!=title:raise ValueError('Rig belongs to a different scene or version')
    def check(a):return type(a) in (float,int) and math.isfinite(a) and abs(a)<=1e5
    for group,keys in [('lights',['p','u','v','radiance','normal']),('probes',['p','lo','hi'])]:
        items=data[group]
        if not isinstance(items,list) or len(items)>24:raise ValueError('Expected up to 24 entries')
        for q in items:
            if not all(isinstance(q[k],list) and len(q[k])==3 and all(map(check,q[k])) for k in keys):raise ValueError('Invalid vector')
            if group=='lights':
                if min(q['radiance'])<0 or not check(q['gain']) or not 0<=q['gain']<=6:raise ValueError('Invalid light')
                axes=[q[k] for k in ['u','v','normal']]
                if min(math.hypot(*v) for v in axes)<1e-5:raise ValueError('Degenerate area light')
                u,v,n=[[x/math.hypot(*a) for x in a] for a in axes]
                if abs(sum(a*b for a,b in zip(u,v)))>1e-4:raise ValueError('Invalid rectangle')
                facing=sum(n[i]*(v[i-2]*u[i-1]-v[i-1]*u[i-2]) for i in range(3))
                if facing<.9999:raise ValueError('Invalid light normal')
            else:
                if not check(q['radius']) or not 0<q['radius']<=100 or any(x>=y for x,y in zip(q['lo'],q['hi'])):raise ValueError('Invalid influence')
    objects=[] if data['version']==1 else data['objects']
    if not isinstance(objects,list):raise ValueError('Invalid object list')
    seen=set()
    for q in objects:
        name=q['name']
        if type(q.get('hidden',False))!=bool:raise ValueError('Invalid visibility')
        if not isinstance(name,str) or not name or name in seen:raise ValueError('Invalid object name')
        seen.add(name)
        for key in ['p','pivot','rotation','scale']:
            v=q[key]
            if not isinstance(v,list) or len(v)!=3 or not all(map(check,v)):raise ValueError('Invalid transform')
        if min(q['scale'])<.01 or max(q['scale'])>100:raise ValueError('Invalid scale')
    data['objects']=objects
    return data

def transform_meshes(scene,rig):
    """Freeze evaluated geometry, then apply the world-space delta in mesh space.
    Retain shear under nonuniform scale. Parents and shared data remain untouched.
    """
    import bpy
    import numpy as np
    from mathutils import Matrix,Vector,Euler
    changes=rig.get('objects',[])
    if not changes:return
    graph=bpy.context.evaluated_depsgraph_get()
    frozen=[]
    for q in changes:
        o=scene.objects.get(q['name'])
        if o is None or o.type!='MESH' or o.hide_render:raise ValueError('Unknown mesh '+q['name'])
        ev=o.evaluated_get(graph)
        m=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=graph)
        world=ev.matrix_world.copy()
        pivot=Vector(q['pivot'])
        # Source names alone are insufficient after recompiling a new layout.
        vertices=np.empty((len(m.vertices),3),'f')
        m.vertices.foreach_get('co',vertices.ravel())
        loops=np.empty(len(m.loops),'i')
        m.loops.foreach_get('vertex_index',loops)
        coords=(vertices[loops]@np.array(world)[:3,:3].T+np.array(world)[:3,3]).astype('f')
        mid=Vector((coords.min(0)+coords.max(0))*.5)
        if (pivot-mid).length>.002:raise ValueError('Mesh pivot changed for '+o.name)
        if q.get('hidden'):
            o.hide_render=True
            bpy.data.meshes.remove(m)
            continue
        rot=Euler(tuple(map(math.radians,q['rotation'])),'XYZ').to_matrix().to_4x4()
        delta=Matrix.Translation(Vector(q['p']))@rot@Matrix.Diagonal((*q['scale'],1))@Matrix.Translation(-pivot)
        m.transform(world.inverted()@delta@world)
        frozen.append((o,m))
    for o,m in frozen:
        o.modifiers.clear()
        o.data=m
    bpy.context.view_layer.update()

def apply(scene,rig):
    import bpy
    from mathutils import Matrix,Vector
    transform_meshes(scene,rig)
    for o in list(scene.objects):
        if o.type=='LIGHT' and o.data.type=='AREA':o.hide_render=True
    for i,q in enumerate(rig['lights']):
        lamp=bpy.data.lights.new('Area %02d'%i,'AREA')
        obj=bpy.data.objects.new(lamp.name,lamp)
        scene.collection.objects.link(obj)
        u,v,n=map(Vector,(q['u'],q['v'],q['normal']))
        z=-n.normalized()
        x=u.normalized()
        rot=Matrix([x,z.cross(x).normalized(),z]).transposed().to_4x4()
        rot.translation=Vector(q['p'])
        obj.matrix_world=rot
        lamp.shape='RECTANGLE'
        lamp.size=2*u.length
        lamp.size_y=2*v.length
        peak=max(q['radiance'])
        lamp.color=[v/max(peak,1e-8) for v in q['radiance']]
        lamp.energy=math.pi*lamp.size*lamp.size_y*peak*q['gain']
    bpy.context.view_layer.update()
