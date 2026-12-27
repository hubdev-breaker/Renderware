import bpy as B,json,os,math
from pathlib import Path
s=B.context.scene
s.cycles.use_denoising=False
s.render.resolution_percentage=int(os.getenv('SIZE',100))
s.render.image_settings.file_format='PNG'
views=json.loads(Path('views.json').read_text())
for name in os.getenv('VIEWS','hall room chair handle').split():
    s.cycles.samples=int(os.getenv('REF_SPP',48 if name in ('room','hall') else 24))
    x,y,z,a,b,*optics=views[name]
    F,cx,cy=optics or (916.48,768,512)
    cam=s.camera.data
    cam.lens=F*36/1536;cam.shift_x=(768-cx)/1536;cam.shift_y=(cy-512)/1536
    s.camera.location=(x,y,z);s.camera.rotation_euler=(math.pi/2+b,0,-a)
    s.render.filepath=str(Path('out',name+'-cycles.png').resolve())
    B.ops.render.render(write_still=True)
