"""Produce an editable master for this scene. Not used during runtime export."""
import bpy as B, numpy as np, json
from pathlib import Path
from mathutils import Vector
from math import pi
out=Path('out').resolve()
B.ops.wm.read_factory_settings(use_empty=True)
sc=B.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=18;sc.cycles.use_denoising=False;sc.cycles.max_bounces=5
sc.cycles.diffuse_bounces=4
sc.cycles.sample_clamp_indirect=8
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=.22
sc.render.resolution_x=1080;sc.render.resolution_y=720;sc.render.resolution_percentage=100
sc.world=B.data.worlds.new('Luz do céu');sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.73,.84,1,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=1.1
def light(name,k,p,d,power,color,w=1,h=1):
    l=B.data.lights.new(name,k);o=B.data.objects.new(name,l)
    sc.collection.objects.link(o);o.location=p;o.rotation_euler=Vector(d).to_track_quat('-Z','Y').to_euler()
    l.energy=power;l.color=color
    if k=='AREA':l.shape='RECTANGLE';l.size=w;l.size_y=h
    else:l.angle=.013
light('Sol','SUN',(0,0,6),(1,-.49,-.512),14,(1,.729,.447))
for i,(x,y) in enumerate([(-1.43,5.235),(-2.86,12.455)]):
    light('Janela','AREA',(x,y,1.73),(1,0,-.19),60,(.84,.92,1),1.96,1.47)
    light('Rebatimento','AREA',(0,y-1.6,2.63),(0,0,-1),45+41*i,(1,.83,.68),2,4)
B.ops.object.camera_add(location=(.075,.11,1.43),rotation=(pi/2-.13,0,.034))
sc.camera=B.context.object;sc.camera.data.lens=21.48;sc.camera.data.clip_start=.03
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
    shader.inputs['Roughness'].default_value=[.86,.42,.47,.37,.81,.235,.49,.96,.59,.29][k]
    shader.inputs['Specular IOR Level'].default_value=[.12,.32,.27,.46,.1,.9,.19,0,.25,.51][k]
    def node(n,x,y):
        t=nodes.new('ShaderNode'+n);t.location=(x,y);return t
    uv=node('UVMap',-1160,80);uv.uv_map='Detail'
    tex=node('TexImage',-950,100);tex.image=tiles[[0,1,2,3,4,0,5,6,0,0][k]]
    link(uv.outputs[0],tex.inputs[0])
    attr=node('VertexColor',-630,380);attr.layer_name='Base'
    if k==7:
        em=node('Emission',-120,600);em.inputs[1].default_value=4.3
        link(tex.outputs[0],em.inputs[0]);link(em.outputs[0],nodes['Material Output'].inputs[0])
        continue
    if k==6:
        gamma=node('Gamma',-500,0);gamma.inputs[1].default_value=1.8
        link(tex.outputs[0],gamma.inputs[0]);link(gamma.outputs[0],shader.inputs[0])
        continue
    gain=[1.25,2.9,2.4,3.2,2.2,.65,1,1,1.4,2.8][k]
    m=node('Math',-620,30);m.operation='MULTIPLY_ADD';m.inputs[1].default_value=gain;m.inputs[2].default_value=1-.502*gain
    link(tex.outputs[0],m.inputs[0])
    mul=node('VectorMath',-315,260);mul.operation='SCALE'
    link(attr.outputs[0],mul.inputs[0]);link(m.outputs[0],mul.inputs['Scale']);link(mul.outputs[0],shader.inputs[0])
    bump=node('Bump',-315,-240);bump.inputs['Strength'].default_value=.24;bump.inputs['Distance'].default_value=.002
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
            st[take]=xyz[take][:,:,[j for j in range(3) if j!=axis]]*2.9
        mesh.uv_layers['Detail'].data.foreach_set('uv',st.ravel())
    mesh.uv_layers.active_index=0
    col=mesh.color_attributes.new(name='Base',type='FLOAT_COLOR',domain='POINT')
    rgba=np.ones((len(v),4),'f');rgba[:,:3]=(v[:,10:13]/255)**2
    col.data.foreach_set('color',rgba.ravel())
B.ops.wm.save_as_mainfile(filepath=str(out/'Casa.blend'),compress=True)
