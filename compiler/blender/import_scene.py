"""Normalize static Blender meshes and materials in memory. Never modify the author's file."""
from pathlib import Path
import bpy as B, numpy as np, sys, json, os, math
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from compiler.blender.principled import principled,source
from compiler.materials.detail import surface_detail
from contracts.assets import FINISHES
out=Path('out').resolve()
spec=json.loads(Path('scene.json').read_text())
settings=spec.get('transport',{})
scene=B.context.scene
if 'rig' in spec and not int(os.environ['RW_CACHE']):
    from compiler.blender import rig
    rig.apply(scene,spec['rig'])
cached=int(os.environ['RW_CACHE'])
size=int(os.environ['RW_SIZE'])
meshes=[o for o in scene.objects if o.type=='MESH' and not o.hide_render]
if not meshes:raise ValueError('Scene has no visible mesh')
def select(group):
    B.ops.object.select_all(action='DESELECT')
    for ob in group:ob.select_set(True)
    B.context.view_layer.objects.active=group[0]

if settings.get('unwrap',True):
    select(meshes)
    B.ops.object.convert(target='MESH')
    meshes=[o for o in scene.objects if o.type=='MESH' and not o.hide_render]
    for o in meshes:
        m=o.data
        if m.users>1:o.data=m=m.copy()
        if 'Atlas' in m.uv_layers:
            raise ValueError('Reserved Atlas layer exists. Use unwrap=false for authored lightmaps.')
        if m.uv_layers.active and 'Detail' not in m.uv_layers:
            m.uv_layers.active.name='Detail'
        uv=m.uv_layers.new(name='Atlas',do_init=False)
        m.uv_layers.active=uv
    select(meshes)
    B.ops.object.mode_set(mode='EDIT')
    B.ops.mesh.select_all(action='SELECT')
    B.ops.uv.smart_project(angle_limit=math.radians(58),island_margin=4/size,margin_method='ADD',scale_to_bounds=True)
    B.ops.object.mode_set(mode='OBJECT')

# Texture identities belong to the source. Assign dense array layers here.
images=[]
def register(image):
    if image not in images:images.append(image)
    return images.index(image)
materials=[]
slots={}
def material_id(mat):
    if mat in slots:return slots[mat]
    if mat is None or not mat.use_nodes:raise ValueError('Assign a node material to every face')
    output=next(n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    bs=source(output.inputs['Surface'])
    if not bs:raise ValueError(mat.name+' has no surface')
    row=dict(tile=0,gain=0,offset=1,gamma=0,emit=0,rough=.5,F0=.04,height=0)
    if bs.type=='EMISSION':
        if any(i.is_linked for i in bs.inputs):raise ValueError('Expected constant emission')
        row.update(emission=list(bs.inputs[0].default_value[:3]),emit=bs.inputs[1].default_value)
    else:
        q=principled(mat,register)
        if 'surfaceDetail' in mat:
            if 'rmTile' in q:raise ValueError('Surface detail and tangent maps are mutually exclusive')
            row['surfaceDetail']=surface_detail(list(mat['surfaceDetail']))
        row.update(F0=((q['ior']-1)/(q['ior']+1))**2,rough=q['rough'])
        if 'tile' in q:
            row.update({k:q[k] for k in ('tile','srgb','rmTile','normalTile') if k in q})
            row.update(height=q.get('height',0),gamma=1)
            if 'rmTile' not in q:row['principled']=q
        else:row['principled']=q
    if 'rw_finish' in mat:
        finish = mat['rw_finish']
        if finish not in FINISHES or 'rmTile' in row:
            raise ValueError('Invalid procedural finish for '+mat.name)
        row['recipe'] = finish
    slots[mat]=len(materials)
    materials.append(row)
    return slots[mat]

# Explicit material tables also accept externally compiled graphs and auxiliary UV pages.
if 'materials' in settings:
    materials=settings['materials']
    for key in settings['textures']:register(B.data.images[key])
dg=B.context.evaluated_depsgraph_get()
casters=[]
labels=[]
local=[];vs=[];fs=[];counts={};base=0
for o in meshes:
    ev=o.evaluated_get(dg)
    m=ev.to_mesh(preserve_all_data_layers=True,depsgraph=dg)
    m.calc_loop_triangles()
    def attr(seq,prop,w=1,dtype='f'):
        x=np.empty((len(seq),w),dtype=dtype);seq.foreach_get(prop,x.ravel());return x
    loop=attr(m.loops,'vertex_index',1,'i').ravel()
    world=np.array(ev.matrix_world)
    p=attr(m.vertices,'co',3)[loop]@world[:3,:3].T+world[:3,3]
    n=attr(m.corner_normals,'vector',3)@np.linalg.inv(world[:3,:3])
    n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-8)
    uv=attr(m.uv_layers['Atlas'].data,'uv',2)
    if not np.isfinite(uv).all() or uv.min()<-1.e-5 or uv.max()>1.00001:raise ValueError('Invalid atlas UVs')
    detail=attr(m.uv_layers['Detail'].data,'uv',2) if 'Detail' in m.uv_layers else uv
    color=np.sqrt(attr(m.color_attributes['Base'].data,'color',4)[loop,:3])*255 if 'Base' in m.color_attributes else np.full((len(loop),3),255)
    color=np.rint(np.clip(color,0,255))
    indices=attr(m.loop_triangles,'loops',3,'i')
    k=np.zeros((len(loop),1),'f')
    # Bit 0 denotes shadow casting. Bit 1 denotes separate lightmap space.
    flags=int(o.visible_shadow) | (2 if o.get('localAtlas') else 0)
    casters.extend([flags]*len(indices))
    if not len(indices):raise ValueError('Empty mesh '+o.name)
    if 'materials' in settings or o.get('localAtlas'):
        ids=np.array([s.material['slot'] for s in o.material_slots])
    else:ids=np.array([material_id(s.material) for s in o.material_slots])
    if o.get('localAtlas'):
        local.append(o.name)
        if o.get('receiver'):ids[:]=0
    labels.append(dict(name=o.name,slots={int(i):s.material.name for i,s in reversed(list(zip(ids,o.material_slots)))}))
    k[indices,0]=ids[attr(m.loop_triangles,'material_index',1,'i')]
    capacity=len(json.loads((out/'local.json').read_text())) if o.get('localAtlas') else len(materials)
    if k.min()<0 or k.max()>=capacity:raise ValueError('Invalid slot on '+o.name)
    if not np.isfinite(p).all() or not np.isfinite(detail).all():raise ValueError('Non-finite vertex data')
    data=np.column_stack([p,n,uv,detail,color,k]).astype('<f4')
    # Deduplicate only bit-identical corner records, retaining every UV seam.
    unique,inv=np.unique(data.view('V56').ravel(),return_inverse=True)
    vertices=unique.view('<f4').reshape(-1,14)
    faces=inv[indices]
    assert np.array_equal(vertices[faces],data[indices])
    vs.append(vertices);fs.append(faces+base);base+=len(vertices)
    counts[o.name]=len(faces)
    ev.to_mesh_clear()
np.vstack(vs).tofile(out/'mesh')
np.vstack(fs).astype('<u4').tofile(out/'index')
(out/'labels.json').write_text(json.dumps(labels))
(out/'geometry.json').write_text(json.dumps(counts,indent=2))
(out/'local-draws.json').write_text(json.dumps(local))

if not 1<=len(materials)<=256:raise ValueError('Expected 1..256 materials')
if local and (not (out/'local.json').exists() or 'localProbe' not in settings):
    raise ValueError('Missing auxiliary page or material table')
np.asarray(casters,'u1').tofile(out/'casters')
for i,im in enumerate(images):
    if im.packed_file:
        (out/f'image{i}').write_bytes(im.packed_file.data)
    else:
        raise ValueError('Pack external images before compilation: '+im.name)
(out/'images.json').write_text(json.dumps(len(images)))
# Sample Blender's actual view transform as a log-shaped 3D LUT.
N=48
ramp=(np.arange(N)/(N-1))**3*16
lut=B.data.images.new('View',width=N*N,height=N,float_buffer=True,alpha=False)
b,g,r=np.meshgrid(ramp,ramp,ramp,indexing='ij')
lut.pixels.foreach_set(np.stack([r,g,b,np.ones_like(r)],-1).astype('f').ravel())
s=B.context.scene;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.dither_intensity=0
lut.save_render(str(out/'view.png'),scene=s)
print(base,counts)
fresh=spec.get('work',{}).get('fresh',[])
if fresh:
    from compiler.blender.probes import trace
    previous=json.loads((out/'lighting.json').read_text())
    trace(scene,out,previous['materials'],{**settings,'positions':[spec['rig']['probes'][j] for j in fresh]})
if not cached:
    from compiler.blender.probes import trace
    if 'rig' in spec:
        settings={**settings,'positions':spec['rig']['probes']}
    trace(scene,out,materials,settings)
    receivers=[o for o in meshes if not o.get('localAtlas') and o.visible_diffuse]
    if not receivers:raise ValueError('No receivers in the main atlas')
    select(receivers)
    sc=scene
    sc.render.engine='CYCLES'
    sc.cycles.samples=int(os.environ['RW_SPP'])
    sc.cycles.use_denoising=False
    sc.cycles.use_adaptive_sampling=False
    image=B.data.images.new('Transport',width=size,height=size,float_buffer=True,alpha=False)
    image.colorspace_settings.name='Non-Color'
    prepared=set()
    for o in B.context.selected_objects:
        o.data.uv_layers.active=o.data.uv_layers['Atlas']
        for slot in o.material_slots:
            mat=slot.material
            if mat in prepared:continue
            prepared.add(mat)
            nodes=mat.node_tree.nodes
            node=nodes.new('ShaderNodeTexImage')
            node.image=image
            nodes.active=node
    if len(B.context.selected_objects)>1:B.ops.object.join()
    for component in ('DIRECT','INDIRECT'):
        B.ops.object.bake(type='DIFFUSE',pass_filter={component},margin=3,margin_type='EXTEND',use_clear=True,uv_layer='Atlas')
        pixels=np.empty((size,size,4),'f')
        image.pixels.foreach_get(pixels.ravel())
        np.save(out/(component.lower()+'.npy'),pixels[:,:,:3])
        print('Bake',component,pixels.max(),flush=True)
