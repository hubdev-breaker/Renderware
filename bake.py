"""Run in Blender on the master file with a shared non-overlapping Atlas UV layer."""
import bpy as B,numpy as np,os,time
from pathlib import Path
out=Path('out').resolve();sc=B.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=int(os.getenv('SPP','24'));sc.cycles.use_denoising=False
sc.cycles.use_adaptive_sampling=False
component=os.getenv('PASS','combined')
assert component in ('combined','direct','indirect')
N=4096 if component=='combined' else int(os.getenv('RES','2048'))
image=B.data.images.new('Diffuse transport',width=N,height=N,float_buffer=True,alpha=False)
image.colorspace_settings.name='Non-Color'
B.ops.object.select_all(action='DESELECT')
for o in sc.objects:
    if o.type!='MESH' or o.hide_render or not o.visible_diffuse:continue
    assert 'Atlas' in o.data.uv_layers
    o.data.uv_layers.active=o.data.uv_layers['Atlas']
    o.select_set(True);B.context.view_layer.objects.active=o
    for slot in o.material_slots:
        mat=slot.material
        if mat.get('prepared'):continue
        nodes=mat.node_tree.nodes;n=nodes.new('ShaderNodeTexImage');n.image=image;nodes.active=n
        mat['prepared']=True
# Combine only the transient bake meshes to avoid clearing a full 4K image per prop.
B.ops.object.join()
print('Baking',sc.cycles.samples,flush=True)
B.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'} if component=='combined' else {component.upper()},margin=2,margin_type='EXTEND',use_clear=True,uv_layer='Atlas')
data=np.empty((N,N,4),'f')
image.pixels.foreach_get(data.ravel())
print(data[:,:,:3].mean((0,1)),data.max())
if component=='combined':
    data[:,:,:3].astype('f2').tofile(out/'transport-final')
else:
    np.save(out/(component+'.npy'),data[:,:,:3].astype('f2'))
