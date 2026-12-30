"""Apply validated edits in memory."""
import math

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
