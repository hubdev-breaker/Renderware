import bpy as b
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
for i,(location,scale,rgb) in enumerate([((3,5,0),(2,2,.08),(.7,.7,.7)),((3,5,.68),(.6,.6,.6),(.08,.35,.61))]):
    b.ops.mesh.primitive_cube_add(location=location,scale=scale)
    o=b.context.object
    o.name='Δ '+str(i)
    mat=b.data.materials.new('α'+str(i));mat.use_nodes=True
    mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.12 if i==0 else .67
    mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*rgb,1)
    o.data.materials.append(mat)
b.ops.object.light_add(type='AREA',location=(2,4,3))
b.context.object.data.energy=180
b.ops.wm.save_as_mainfile(filepath=str(Path('unit.blend').resolve()))
