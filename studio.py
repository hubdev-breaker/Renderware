"""Generate independent Cycles controls and read the material graphs back into the compiler."""
import bpy as B,json,sys,math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path.cwd()))
from materials import principled
out=Path('out');out.mkdir(exist_ok=True)
B.ops.wm.read_factory_settings(use_empty=True)
sc=B.context.scene
sc.render.engine='CYCLES';sc.cycles.samples=48
sc.cycles.use_denoising=False
sc.render.resolution_x=480;sc.render.resolution_y=360;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.view_settings.view_transform='Standard';sc.render.dither_intensity=0
sc.world=B.data.worlds.new('World');sc.world.use_nodes=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.28,.32,.39,1)
B.ops.object.camera_add(location=(0,-2.95,1.32))
cam=sc.camera=B.context.object;cam.data.lens=55
cam.rotation_euler=(Vector((0,0,.51))-cam.location).to_track_quat('-Z','Y').to_euler()
B.ops.object.light_add(type='SUN',location=(2,-2,4))
sun=B.context.object;sun.data.energy=4.5;sun.data.angle=.17
sun.rotation_euler=Vector((-.55,-.52,.72)).to_track_quat('Z','Y').to_euler()
B.ops.mesh.primitive_plane_add(size=100)
floor=B.context.object
mat=B.data.materials.new('Grid');mat.use_nodes=True;floor.data.materials.append(mat)
nt=mat.node_tree;checker=nt.nodes.new('ShaderNodeTexChecker')
checker.inputs[1].default_value=(.38,.32,.245,1);checker.inputs[2].default_value=(.07,.085,.1,1)
checker.inputs[3].default_value=3.
nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'],checker.inputs[0])
d=nt.nodes.new('ShaderNodeBsdfDiffuse');nt.links.new(checker.outputs[0],d.inputs[0])
nt.links.new(d.outputs[0],nt.nodes.get('Material Output').inputs[0])
B.ops.mesh.primitive_uv_sphere_add(segments=128,ring_count=64,radius=.5,location=(0,0,.5))
obj=B.context.object;B.ops.object.shade_smooth()
result=[]
for i,q in enumerate(json.load(open('samples.json'))):
    mat=B.data.materials.new(q['name']);mat.use_nodes=True;obj.data.materials.clear();obj.data.materials.append(mat)
    nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');bs.inputs[0].default_value=(*q['color'],1)
    for k,key in [('rough','Roughness'),('metal','Metallic'),('ior','IOR'),('transmission','Transmission Weight'),
                  ('anisotropy','Anisotropic'),('rotation','Anisotropic Rotation'),('coat','Coat Weight'),
                  ('coatIOR','Coat IOR'),('coatRough','Coat Roughness'),('subsurface','Subsurface Weight')]:
        if k in q:bs.inputs[key].default_value=q[k]
    if 'radius' in q:
        bs.inputs['Subsurface Scale'].default_value=1;bs.inputs['Subsurface Radius'].default_value=q['radius']
    if 'absorption' in q:
        volume=nt.nodes.new('ShaderNodeVolumeAbsorption');density=max(q['absorption'])
        volume.inputs['Density'].default_value=density
        volume.inputs['Color'].default_value=(*(1-a/density for a in q['absorption']),1)
        nt.links.new(volume.outputs[0],nt.nodes.get('Material Output').inputs['Volume'])
    result.append(dict(name=mat.name,**principled(mat)))
    sc.render.filepath=str((out/f'studio-{i}.png').resolve())
    B.ops.render.render(write_still=True)
(out/'surfaces.json').write_text(json.dumps(result,indent=2))
