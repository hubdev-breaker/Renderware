import bpy as B,json,os,math
from pathlib import Path
s=B.context.scene
s.cycles.samples=int(os.getenv('REF_SPP',16));s.cycles.use_denoising=False
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
views=json.loads(Path('views.json').read_text())
for name in os.getenv('VIEWS','hall room chair handle').split():
    x,y,z,a,b=views[name]
    s.camera.location=(x,y,z);s.camera.rotation_euler=(math.pi/2+b,0,-a)
    s.render.filepath=str(Path('out',name+'-cycles.png').resolve())
    B.ops.render.render(write_still=True)
