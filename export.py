"""Export evaluated Blender loop attributes, not authoring primitives."""
import bpy as B,numpy as np, json
from pathlib import Path
out=Path('out').resolve();out.mkdir(exist_ok=True)
dg=B.context.evaluated_depsgraph_get()
local=[];vs=[];fs=[];counts={};base=0
for o in B.context.scene.objects:
    if o.type!='MESH' or o.hide_render:continue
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
    uv,detail=[attr(m.uv_layers[name].data,'uv',2) for name in ['Atlas','Detail']]
    color=np.sqrt(attr(m.color_attributes['Base'].data,'color',4)[loop,:3])*255
    indices=attr(m.loop_triangles,'loops',3,'i')
    k=np.empty((len(loop),1),'f')
    slots=np.array([s.material['slot'] for s in o.material_slots])
    if o.get('localAtlas'):
        local.append(o.name)
        if o.get('receiver'):slots[:]=0
    k[indices,0]=slots[attr(m.loop_triangles,'material_index',1,'i')]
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
(out/'geometry.json').write_text(json.dumps(counts,indent=2))
(out/'local-draws.json').write_text(json.dumps(local))
for im in B.data.images:
    if im.packed_file and im.name.startswith('t') and im.name.endswith('.jpg'):
        (out/im.name).write_bytes(im.packed_file.data)
# Sample Blender's actual view transform as a log-shaped 3D LUT.
N=48
ramp=(np.arange(N)/(N-1))**3*16
lut=B.data.images.new('View',width=N*N,height=N,float_buffer=True,alpha=False)
b,g,r=np.meshgrid(ramp,ramp,ramp,indexing='ij')
lut.pixels.foreach_set(np.stack([r,g,b,np.ones_like(r)],-1).astype('f').ravel())
s=B.context.scene;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.dither_intensity=0
lut.save_render(str(out/'view.png'),scene=s)
print(base,counts)
