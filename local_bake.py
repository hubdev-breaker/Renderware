"""Independent linear diffuse passes plus a local angular radiance capture."""
import bpy as B,numpy as np,json,os
from pathlib import Path
from math import pi
root=Path('out').resolve()
s=B.context.scene
s.cycles.use_adaptive_sampling=False
s.cycles.use_denoising=False
s.cycles.samples=int(os.getenv('LOCAL_SPP',48))
s.render.engine='CYCLES'
objects=[o for o in s.objects if o.get('localAtlas')]
N=1024
if os.getenv('PANORAMA'):
    for o in objects:
        if not o.get('receiver'):
            o.hide_render=True
    cam=s.camera;cam.location=json.loads(Path('scene_layout.json').read_text())['probe'];cam.rotation_euler=(pi/2,0,0)
    cam.data.type='PANO';cam.data.panorama_type='EQUIRECTANGULAR'
    s.render.resolution_x=N;s.render.resolution_y=N//2;s.render.resolution_percentage=100
    s.render.image_settings.file_format='OPEN_EXR'
    s.render.filepath=str(root/'local.exr')
    B.ops.render.render(write_still=True)
    image=B.data.images.load(s.render.filepath)
    x=np.empty((N//2,N,4),'f');image.pixels.foreach_get(x.ravel())
    np.save(root/'sky.npy',x[:,:,:3])
else:
    image=B.data.images.new('Local',width=N,height=N,float_buffer=True,alpha=False)
    image.colorspace_settings.name='Non-Color'
    B.ops.object.select_all(action='DESELECT')
    if os.getenv('OPAQUE'):
        for m in B.data.materials:
            if not m.use_nodes:continue
            for n in m.node_tree.nodes:
                if n.type=='MIX_SHADER' and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type=='LIGHT_PATH':
                    m.node_tree.links.remove(n.inputs[0].links[0]);n.inputs[0].default_value=0.
    for o in objects:
        o.select_set(True);B.context.view_layer.objects.active=o
        o.data.uv_layers.active=o.data.uv_layers['Atlas']
        for slot in o.material_slots:
            m=slot.material
            if m.get('prepared'):continue
            nodes=m.node_tree.nodes;n=nodes.new('ShaderNodeTexImage');n.image=image;nodes.active=n
            m['prepared']=True
    B.ops.object.join()
    for p in ['DIRECT','INDIRECT']:
        B.ops.object.bake(type='DIFFUSE',pass_filter={p},margin=4,margin_type='EXTEND',use_clear=True,uv_layer='Atlas')
        x=np.empty((N,N,4),'f');image.pixels.foreach_get(x.ravel())
        np.save(root/('local-'+('opaque' if os.getenv('OPAQUE') else p)+'.npy'),x[:,:,:3])
        print(p,x.max(),flush=True)
        if os.getenv('OPAQUE'):break
