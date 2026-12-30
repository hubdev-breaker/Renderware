"""Render the original Blender scenes with isolated edits. Run via blender -b ... -P."""
import bpy as B
from pathlib import Path
import sys,json,math,os
from mathutils import Matrix,Vector
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]).resolve()
out.mkdir(exist_ok=True,parents=True)
s=B.context.scene
p=Path(B.data.filepath)
spec=json.loads(p.with_name('scene.json').read_text())
key='Casa' if spec['title']=='Casa' else 'Aurea'
case=json.loads(Path(__file__).with_name('edits.json').read_text())[key]
camera=B.data.cameras.new('Matched view')
eye=B.data.objects.new('Matched view',camera)
s.collection.objects.link(eye)
s.camera=eye
camera.clip_start=.03
camera.clip_end=30
camera.dof.use_dof=False
r=s.render
r.engine='CYCLES'
r.resolution_percentage=100
r.resolution_x,r.resolution_y=384,256
r.pixel_aspect_x=r.pixel_aspect_y=1
r.image_settings.file_format='PNG'
r.image_settings.color_mode='RGB'
r.image_settings.color_depth='8'
r.dither_intensity=0
r.use_compositing=False
r.use_sequencer=False
r.use_persistent_data=True
s.cycles.samples=int(os.environ.get('SPP','32'))
s.cycles.use_adaptive_sampling=False
s.cycles.use_denoising=False
s.cycles.seed=319
s.cycles.device='CPU'
light=s.objects[case['lamp']]
obj=s.objects[case['object']]
energy=light.data.energy
rgb=light.data.color[:]
lp,op=light.location.copy(),obj.location.copy()
print('REF',key,case,energy,rgb,s.cycles.samples,s.cycles.max_bounces,flush=True)
sweep=os.getenv('ALL_VIEWS')
for i in (range(len(spec['views'])) if sweep else [case['view']]):
    pose=spec['views'][i]['pose']
    if os.getenv('CORNER'):
        pose=[-0.28278832687526156, 1.0227358638718613, 1.427, 2.3515924901923446, 0.32, 801.7777777777777, 768, 512]
        r.resolution_x,r.resolution_y=451,768
    x,y,z,a,b=pose[:5]
    f,cx,cy=pose[5:] or [916.48,768,512]
    ca,sa,cb,sb=math.cos(a),math.sin(a),math.cos(b),math.sin(b)
    eye.matrix_world=Matrix(((ca,-sa*sb,-sa*cb,x),(-sa,-ca*sb,-ca*cb,y),(0,cb,-sb,z),(0,0,0,1)))
    camera.sensor_fit='HORIZONTAL'
    camera.lens=f*camera.sensor_width/1536
    camera.shift_x=(768-cx)/1536
    camera.shift_y=(cy-512)/1536
    if os.getenv('CORNER'):
        camera.lens=.84*camera.sensor_width
        r.filepath=str(out/'corner.png')
        B.ops.render.render(write_still=True)
        break
    if sweep:
        s.cycles.seed=320
        r.filepath=str(out/f'{key}-{i}.png')
        B.ops.render.render(write_still=True)
        continue
    for test in args[1:] or ['base','off','color','light','move','remove']:
        light.data.energy=0 if test=='off' else energy
        light.data.color=[c*t for c,t in zip(rgb,case['tint'])] if test=='color' else rgb
        light.location=lp+Vector(case['lightStep']) if test=='light' else lp
        obj.location=op+Vector(case['objectStep']) if test=='move' else op
        obj.hide_render=test=='remove'
        B.context.view_layer.update()
        r.filepath=str(out/f'{key}-{test}.png')
        B.ops.render.render(write_still=True)
