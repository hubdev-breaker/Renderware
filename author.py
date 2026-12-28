"""Produce an editable master for this scene. Not used during runtime export."""
import bpy as B, numpy as np, json
from pathlib import Path
from mathutils import Vector
from math import pi
out=Path('out').resolve()
B.ops.wm.read_factory_settings(use_empty=True)
sc=B.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=96;sc.cycles.use_denoising=False;sc.cycles.max_bounces=2
sc.cycles.diffuse_bounces=1
sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.03;sc.cycles.adaptive_min_samples=16
sc.render.dither_intensity=0
sc.cycles.use_light_tree=False
sc.cycles.sample_clamp_indirect=1.25
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=-.07
sc.render.resolution_x=1080;sc.render.resolution_y=720;sc.render.resolution_percentage=100
sc.world=B.data.worlds.new('Luz do céu');sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.73,.84,1,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.23
def light(name,k,p,d,power,color,w=1,h=1):
    l=B.data.lights.new(name,k);o=B.data.objects.new(name,l)
    sc.collection.objects.link(o);o.location=p;o.rotation_euler=Vector(d).to_track_quat('-Z','Y').to_euler()
    l.energy=power;l.color=color
    if k=='AREA':l.shape='RECTANGLE';l.size=w;l.size_y=h
    else:l.angle=.017
light('Sol','SUN',(0,0,6),(1,-.464,-.552),22.5,(1,.705,.414))
for i,(x,y) in enumerate([(-1.57,5.465),(-3.03,12.535),(-3.03,17.785)]):
    light('Janela','AREA',(x,y,1.73),(1,0,-.19),76,(.83,.904,1),1.96,1.47)
    light('Rebatimento','AREA',(0,y-1.6,2.63),(0,0,-1),24+23*min(i,1),(1,.855,.708),2,4)
light('Rebatedor da entrada','AREA',(.32,.31,1.93),(-.35,1,-.23),21,(1,.88,.78),1.34,1.47)
light('Luz do corredor','AREA',(.06,7.84,1.98),(-.28,1,-.34),28,(1,.83,.67),1.35,1.48)
light('Rebatimento do vão','AREA',(-1.26,10.32,2.12),(-.28,1,-1),27,(1,.9,.79),1.2,1.2)
for key,t in json.loads(Path('views.json').read_text()).items():
    if key not in ['room','hall','bedroom']:continue
    x,y,z,a,b,*optics=t;F,cx,cy=optics or (916.48,768,512)
    B.ops.object.camera_add(location=(x,y,z),rotation=(pi/2+b,0,-a))
    cam=B.context.object;cam.name=key
    cam.data.lens=F*36/1536;cam.data.clip_start=.03
    cam.data.shift_x=(768-cx)/1536;cam.data.shift_y=(cy-512)/1536
    if key=='hall':sc.camera=cam
V=np.fromfile(out/'input.mesh','<f4').reshape(-1,14)
F=np.fromfile(out/'input.index','<u4').reshape(-1,3)
groups=np.empty(len(F),object);tags=json.loads((out/'tags.json').read_text())+[[len(F),'']]
for (a,name),(b,_) in zip(tags,tags[1:]):groups[a:b]=name
tiles=[B.data.images.load(str(out/f't{i}.jpg')) for i in range(7)]
for t in tiles:t.colorspace_settings.name='Non-Color';t.pack()
materials=[]
for k,name in enumerate(['Cal','Nogueira','Calcário','Couro','Linho','Latão','Paisagem','Exterior','Folhas','Grés']):
    mat=B.data.materials.new(name);mat.use_nodes=True;mat['slot']=k;materials.append(mat)
    nodes=mat.node_tree.nodes;link=mat.node_tree.links.new
    shader=nodes.get('Principled BSDF')
    if k==5:shader.inputs['IOR'].default_value=2.22
    shader.inputs['Roughness'].default_value=[.81,.387,.31,.395,.83,.206,.55,.96,.56,.39][k]
    shader.inputs['Specular IOR Level'].default_value=[.12,.33,.42,.53,.1,.9,.15,0,.25,.42][k]
    def node(n,x,y):
        t=nodes.new('ShaderNode'+n);t.location=(x,y);return t
    uv=node('UVMap',-1160,80);uv.uv_map='Detail'
    tex=node('TexImage',-950,100);tex.image=tiles[[0,1,2,3,4,0,5,6,0,0][k]]
    link(uv.outputs[0],tex.inputs[0])
    attr=node('VertexColor',-630,380);attr.layer_name='Base'
    if k==7:
        mat.cycles.emission_sampling='NONE'
        em=node('Emission',-120,600);em.inputs[1].default_value=4.2
        g=node('Gamma',-500,0);g.inputs[1].default_value=2.13;link(tex.outputs[0],g.inputs[0]);link(g.outputs[0],em.inputs[0]);link(em.outputs[0],nodes['Material Output'].inputs[0])
        continue
    if k==6:
        gamma=node('Gamma',-500,0);gamma.inputs[1].default_value=2.12
        link(tex.outputs[0],gamma.inputs[0]);link(gamma.outputs[0],shader.inputs[0])
        continue
    gain=[1.36,2.12,2.15,2.37,2.18,.65,1,1,1.4,4.15][k]
    m=node('Math',-620,30);m.operation='MULTIPLY_ADD';m.inputs[1].default_value=gain;m.inputs[2].default_value=1-[.502,.257,.502,.418,.502,.502,.502,.502,.502,.502][k]*gain
    link(tex.outputs[0],m.inputs[0])
    mul=node('VectorMath',-315,260);mul.operation='SCALE'
    link(attr.outputs[0],mul.inputs[0]);link(m.outputs[0],mul.inputs['Scale']);link(mul.outputs[0],shader.inputs[0])
    bump=node('Bump',-315,-240);bump.inputs['Strength'].default_value=.36;bump.inputs['Distance'].default_value=[.002,.0017,.0042,.003,.004,.001,0,0,.001,.004][k]
    link(tex.outputs[0],bump.inputs['Height']);link(bump.outputs[0],shader.inputs['Normal'])
for name in dict.fromkeys(groups):
    idx,faces=np.unique(F[groups==name].reshape(-1),return_inverse=True)
    v=V[idx];f=faces.reshape(-1,3)
    mesh=B.data.meshes.new(name);mesh.from_pydata(v[:,:3].tolist(),[],f.tolist());mesh.update()
    o=B.data.objects.new(name,mesh);sc.collection.objects.link(o)
    if name=='Jardim':
        o.visible_shadow=False;o.visible_diffuse=False
    kinds=v[f[:,0],13].astype(int)
    slots,inv=np.unique(kinds,return_inverse=True)
    for k in slots:mesh.materials.append(materials[k])
    mesh.polygons.foreach_set('material_index',inv.astype('i'))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
    mesh.normals_split_custom_set_from_vertices(v[:,3:6].tolist())
    for key,c in [('Atlas',6),('Detail',8)]:
        uv=mesh.uv_layers.new(name=key)
        uv.data.foreach_set('uv',v[f.ravel(),c:c+2].ravel())
    if name=='Poltrona':
        st=v[f,8:10].copy()
        xyz=v[f,:3]
        normal=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
        cut=np.abs(normal).argmax(axis=1)
        for axis in range(3):
            take=(cut==axis)&(v[f[:,0],13]==3)
            st[take]=xyz[take][:,:,[j for j in range(3) if j!=axis]]*1.74
        mesh.uv_layers['Detail'].data.foreach_set('uv',st.ravel())
    mesh.uv_layers.active_index=0
    col=mesh.color_attributes.new(name='Base',type='FLOAT_COLOR',domain='POINT')
    rgba=np.ones((len(v),4),'f');rgba[:,:3]=(v[:,10:13]/255)**2
    col.data.foreach_set('color',rgba.ravel())
# Add the bed last so it can be skipped at the portal without copying buffers.
import sys
sys.path.insert(0,str(Path.cwd()))
import bed
p,n,uv,f,_=bed.load()
mesh=B.data.meshes.new('Cama')
mesh.from_pydata(p.tolist(),[],f.tolist());mesh.update()
o=B.data.objects.new('Cama',mesh);sc.collection.objects.link(o)
mesh.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
mesh.normals_split_custom_set_from_vertices(n.tolist())
for key,st in [('Atlas',(3075+1018*uv)/4096),('Detail',uv)]:
    layer=mesh.uv_layers.new(name=key)
    layer.data.foreach_set('uv',st[f.ravel()].astype('f').ravel())
mesh.uv_layers.active_index=0
col=mesh.color_attributes.new(name='Base',type='FLOAT_COLOR',domain='POINT')
col.data.foreach_set('color',np.ones(len(p)*4,'f'))
mat=B.data.materials.new('Cama • madeira e tecido');mat.use_nodes=True;mat['slot']=10
mesh.materials.append(mat)
nodes=mat.node_tree.nodes;link=mat.node_tree.links.new
shader=nodes.get('Principled BSDF')
coord=node('UVMap',-1150,0);coord.uv_map='Detail'
def texture(i,y):
    im=B.data.images.load(str(out/f't{i}.jpg'));im.pack()
    if i!=7:im.colorspace_settings.name='Non-Color'
    t=node('TexImage',-920,y);t.image=im
    link(coord.outputs[0],t.inputs[0])
    return t.outputs[0]
link(texture(7,460),shader.inputs[0])
sep=node('SeparateColor',-480,0);link(texture(8,90),sep.inputs[0])
link(sep.outputs[1],shader.inputs['Roughness']);link(sep.outputs[2],shader.inputs['Metallic'])
normal=node('NormalMap',-450,-370);normal.uv_map='Detail'
link(texture(9,-310),normal.inputs['Color']);link(normal.outputs[0],shader.inputs['Normal'])
B.ops.wm.save_as_mainfile(filepath=str(out/'Casa.blend'),compress=True)
