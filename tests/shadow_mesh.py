"""Evaluated opaque casters shared by Blender visibility tests."""
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

def build():
    dg=bpy.context.evaluated_depsgraph_get()
    points=[];faces=[]
    for item in bpy.context.scene.objects:
        if item.type!='MESH' or item.hide_render or not item.visible_shadow:continue
        ev=item.evaluated_get(dg)
        m=ev.to_mesh()
        m.calc_loop_triangles()
        verts=np.empty((len(m.vertices),3),'f')
        m.vertices.foreach_get('co',verts.ravel())
        a=np.array(ev.matrix_world)
        tri=np.empty((len(m.loop_triangles),3),'i')
        m.loop_triangles.foreach_get('vertices',tri.ravel())
        faces.extend((tri+len(points)).tolist())
        points.extend((verts@a[:3,:3].T+a[:3,3]).tolist())
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(points,faces,all_triangles=True),len(faces)
