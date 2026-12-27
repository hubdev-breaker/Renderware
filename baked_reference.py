"""Independently render the baked diffuse appearance inside Blender."""
import bpy as B, os, math, json
from pathlib import Path
sc=B.context.scene
out=Path('out').resolve()
im=B.data.images.load(str(out/'light.png'));im.colorspace_settings.name='Non-Color'
for mat in B.data.materials:
    if not mat.use_nodes or 'slot' not in mat or mat['slot']==7:continue
    nodes=mat.node_tree.nodes;link=mat.node_tree.links.new
    base=nodes['Principled BSDF'].inputs[0].links[0].from_socket
    uv=nodes.new('ShaderNodeUVMap');uv.uv_map='Atlas'
    def vector(op,x,c):
        n=nodes.new('ShaderNodeVectorMath');n.operation=op
        link(x,n.inputs[0])
        if isinstance(c,tuple):n.inputs[1].default_value=c
        else:link(c,n.inputs[1])
        return n.outputs[0]
    co=vector('ADD',vector('MULTIPLY',uv.outputs[0],(1,-1,1)),(0,1,0))
    tex=nodes.new('ShaderNodeTexImage');tex.image=im;link(co,tex.inputs[0])
    # 2^(5*x) - 1 using Blender vector math and separate scalar power nodes
    sep=nodes.new('ShaderNodeSeparateXYZ');link(tex.outputs[0],sep.inputs[0])
    comb=nodes.new('ShaderNodeCombineXYZ')
    for i in range(3):
        n=nodes.new('ShaderNodeMath');n.operation='POWER';n.inputs[0].default_value=32
        link(sep.outputs[i],n.inputs[1]);link(n.outputs[0],comb.inputs[i])
    value=vector('MULTIPLY',base,vector('ADD',comb.outputs[0],(-1,-1,-1)))
    em=nodes.new('ShaderNodeEmission');link(value,em.inputs[0])
    link(em.outputs[0],nodes['Material Output'].inputs[0])
sc.cycles.samples=3;sc.cycles.use_denoising=False
for name,pose in json.loads(Path('views.json').read_text()).items():
    x,y,z,a,b,*optics=pose
    F,cx,cy=optics or (916.48,768,512)
    cam=sc.camera.data
    cam.lens=F*36/1536;cam.shift_x=(768-cx)/1536;cam.shift_y=(cy-512)/1536
    sc.camera.location=(x,y,z);sc.camera.rotation_euler=(math.pi/2+b,0,-a)
    sc.render.filepath=str(out/(name+'-baked.png'))
    B.ops.render.render(write_still=True)
