"""Build a sunlit test scene in an empty directory without any authored examples."""
from pathlib import Path
import os,subprocess,tempfile,shutil,sys,json
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='scene check ') as tmp:
    wd=Path(tmp)
    for part in ('assets','compiler','contracts','distribution','runtime','player','tools'):
        shutil.copytree(root/part,wd/part)
    for p in (root/'compile.py',root/'tests/render.py',root/'tests/check.py'):shutil.copy(p,wd)
    (wd/'generate.py').write_text("""
import bpy,math
from pathlib import Path
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.world=bpy.data.worlds.new('sky')
s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.1,.15,.3,1)
for i,fn in enumerate([bpy.ops.mesh.primitive_plane_add,bpy.ops.mesh.primitive_torus_add,bpy.ops.mesh.primitive_uv_sphere_add]):
    fn(location=[(-12,5,2),(-12,5,3.4),(-12,5,3.4)][i])
    o=bpy.context.object
    o.name='Element '+str(27-i)
    o.scale=[(4.,4.,1.),(1.,1.1,1.),(.46,.46,.46)][i]
    o.rotation_euler[0]=[0,1.21,0][i]
    m=bpy.data.materials.new('Coating '+str(i))
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(.35,.23,.12,1)
    bs.inputs['Roughness'].default_value=.18+.14*i
    if i==2:m['surfaceDetail']=[275.,.82,.36,.15]
    if i==0:m['surfaceDetail']=[0.,.74,.44,0.]
    if i==1:
        im=bpy.data.images.new('Bands',width=64,height=64)
        im.pixels[:]=[v for k in range(4096) for v in (.48+.3*math.cos(k*math.pi/8),.3,.8,1.)]
        im.pack()
        tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=im
        m.node_tree.links.new(tex.outputs[0],bs.inputs['Base Color'])
    o.data.materials.append(m)
bpy.ops.object.light_add(type='SUN',rotation=(.54,.33,0))
bpy.context.object.data.energy=3
bpy.ops.wm.save_as_mainfile(filepath=str(Path('test scene.blend').resolve()))
""")
    spec=dict(source='test scene.blend',title='Orbit',transport={'grid':[1,3],'height':.58},
        views=[dict(label='A',pose=[-12,1.4,4.2,0,-.23]),dict(label='B',pose=[-15,5,3.5,1.57,0])],
        render={'reflectionPlane':2,'detail':.5,'triplanar':{'1':.8}})
    (wd/'manifest.json').write_text(json.dumps(spec))
    def call(*args,**opts):
        subprocess.run(args,cwd=wd,check=True,env=dict(os.environ,PWD=str(wd),LP_NUM_THREADS='2',**opts))
    call('blender','-t','2','-b','--python-exit-code','1','-P',str(wd/'generate.py'))
    call(sys.executable,'compile.py','manifest.json','test.html','--size','512','--spp','3')
    call(sys.executable,'check.py','test.html')
    html=(wd/'test.html').read_text()
    assert '#define MICRO_SURFACE' in html and '#define TRI_SCALE' in html
    for k in ['light','medium','maximum']:
        call(sys.executable,'render.py','test.html',k,SIZE='480x320',PROFILE=k,ADAPTIVE='1',COMPACT='1')
    spec['render']['triplanar']={'232':1.1}
    (wd/'manifest.json').write_text(json.dumps(spec))
    bad=subprocess.run([sys.executable,'compile.py','manifest.json','test.html','--cached'],cwd=wd,capture_output=True)
    assert bad.returncode and b'Projection requires' in bad.stderr and (wd/'test.html').read_text()==html
    print('PASS: generated scene, absolute offset, Unicode-independent names, nonuniform scales, packed texture, directional lighting, 1x3 probe lattice, two views, all three profiles')
