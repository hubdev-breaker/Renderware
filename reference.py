"""Capture independent, linear Cycles passes. Composite them with resolve.py."""
import bpy as B,json,os,math
from pathlib import Path
s=B.context.scene
s.cycles.use_denoising=False
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.045
s.cycles.adaptive_min_samples=16
s.render.resolution_percentage=int(os.getenv('SIZE',100))
s.render.image_settings.file_format='PNG'
layer=s.view_layers[0]
for k in ('diffuse_direct','diffuse_indirect','diffuse_color','normal','z','emit'):
    setattr(layer,'use_pass_'+k,True)
s.use_nodes=True
tree=s.node_tree
tree.nodes.clear()
source=tree.nodes.new('CompositorNodeRLayers')
file=tree.nodes.new('CompositorNodeOutputFile')
file.format.file_format='OPEN_EXR';file.format.color_mode='RGB';file.format.color_depth='32';file.format.exr_codec='ZIP'
file.file_slots.clear()
for k in ['Image','Depth','Normal','DiffCol','DiffDir','DiffInd','Emit']:
    file.file_slots.new(k)
    tree.links.new(source.outputs[k],file.inputs[k])
result=tree.nodes.new('CompositorNodeComposite')
tree.links.new(source.outputs['Image'],result.inputs[0])
views=json.loads(Path('views.json').read_text())
if os.getenv('HOLDOUT'):views.update(json.loads(Path('holdout.json').read_text()))
for name in os.getenv('VIEWS','room hall chair handle threshold window bedroom bed').split():
    s.cycles.samples=int(os.getenv('REF_SPP',56 if name in ('room','hall') else 40))
    x,y,z,a,b,*optics=views[name]
    F,cx,cy=optics or (916.48,768,512)
    cam=s.camera.data
    cam.lens=F*36/1536;cam.shift_x=(768-cx)/1536;cam.shift_y=(cy-512)/1536
    s.camera.location=(x,y,z);s.camera.rotation_euler=(math.pi/2+b,0,-a)
    file.base_path=str(Path('out/passes',name).resolve())
    s.render.filepath=str(Path('out',name+'-raw.png').resolve())
    B.ops.render.render(write_still=True)
