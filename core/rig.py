"""Apply a reviewed visor lighting file to Blender's in-memory scene only."""
import json,math
from pathlib import Path

def read(path,title):
    data=json.loads(Path(path).read_text())
    if data.get('version')!=1 or data.get('scene')!=title:raise ValueError('Rig belongs to a different scene or version')
    def check(a):return type(a) in (float,int) and math.isfinite(a) and abs(a)<=1e5
    for group,keys in [('lights',['p','u','v','radiance','normal']),('probes',['p','lo','hi'])]:
        items=data[group]
        if not isinstance(items,list) or len(items)>24:raise ValueError('Expected up to 24 entries')
        for q in items:
            if not all(isinstance(q[k],list) and len(q[k])==3 and all(map(check,q[k])) for k in keys):raise ValueError('Invalid vector')
            if group=='lights':
                if min(q['radiance'])<0 or not check(q['gain']) or not 0<=q['gain']<=6:raise ValueError('Invalid light')
                if min(math.hypot(*q[k]) for k in ['u','v','normal'])<1e-6:raise ValueError('Degenerate area light')
            else:
                if not check(q['radius']) or not 0<q['radius']<=100 or any(x>=y for x,y in zip(q['lo'],q['hi'])):raise ValueError('Invalid influence')
    return data

def apply(scene,rig):
    import bpy
    from mathutils import Matrix,Vector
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
