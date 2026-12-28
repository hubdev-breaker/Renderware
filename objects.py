"""Author the console still life in metres. Run once on the clean Casa master."""
import bpy as B, bmesh, sys, json, numpy as np
from pathlib import Path
from math import sin,cos,pi,hypot
sys.path.insert(0,str(Path.cwd()))
from materials import principled
sc=B.context.scene
out=Path('out')
assert not any(o.get('localAtlas') for o in sc.objects)
sc.cycles.max_bounces=7
sc.cycles.transmission_bounces=6
sc.cycles.diffuse_bounces=2
sc.cycles.glossy_bounces=2
table=B.data.objects['Consola']
z0=max(p.center.z for p in table.data.polygons)
# Split only the receiver surface, retaining its actual grain UVs and normals.
top=table.copy();top.data=table.data.copy();top.name='Tampo'
sc.collection.objects.link(top)
for o in [top,table]:
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if (abs(f.calc_center_median().z-z0)<1.e-6)==(o==table)],context='FACES')
    bm.to_mesh(o.data);bm.free();o.data.update()
top.data.normals_split_custom_set_from_vertices([(0,0,1)]*len(top.data.vertices))
top['localAtlas']=True
top['receiver']=True
m=top.data
wood=top.material_slots[m.polygons[0].material_index].material
info=json.loads((out/'lighting.json').read_text())
rows=[info['materials'][wood['slot']]]
for i,l in enumerate(m.loops):
    x,y,_=m.vertices[l.vertex_index].co
    m.uv_layers['Atlas'].data[i].uv=((5+(x+1.193032)*860)/1024,(5+(y-1.87294)*868)/1024)
def material(label,color,rough,metal=0,coat=0,aniso=0,sss=0,scale=.01,glass=False):
    mat=B.data.materials.new(label);mat.use_nodes=True;mat['slot']=len(rows)
    nodes=mat.node_tree.nodes;links=mat.node_tree.links
    bs=nodes.get('Principled BSDF');output=nodes.get('Material Output')
    for key,value in [('Base Color',(*color,1)),('Roughness',rough),('Metallic',metal),
          ('Coat Weight',coat),('Coat Roughness',.115),('Anisotropic',aniso),('Subsurface Weight',sss),
          ('Subsurface Scale',scale),('Transmission Weight',int(glass)),('IOR',1.51)]:
        bs.inputs[key].default_value=value
    if glass:
        absorption=nodes.new('ShaderNodeVolumeAbsorption')
        absorption.inputs[0].default_value=(.065,.79,.62,1)
        absorption.inputs[1].default_value=115
        links.new(absorption.outputs[0],output.inputs['Volume'])
    q=principled(mat)
    rows.append(dict(name=label,principled=q))
    if glass:
        # Transparent shadow paths let volume absorption filter direct light.
        mix=nodes.new('ShaderNodeMixShader');shadow=nodes.new('ShaderNodeBsdfTransparent')
        path=nodes.new('ShaderNodeLightPath')
        shadow.inputs[0].default_value=(.90,.90,.90,1)
        links.new(path.outputs['Is Shadow Ray'],mix.inputs[0])
        links.new(bs.outputs[0],mix.inputs[1]);links.new(shadow.outputs[0],mix.inputs[2])
        links.new(mix.outputs[0],output.inputs['Surface'])
    return mat
glass=material('Vidro soprado',(.995,1.,.998),.08,glass=True)
gold=material('Latão escovado',(.88,.512,.212),.28,1,aniso=.65)
wax=material('Cera de abelha',(.97,.647,.323),.39,sss=.78,scale=.026)
wick=material('Pavio',(.036,.012,.005),.86)
glaze=material('Grés azul',(.018,.098,.125),.38,coat=.96)
fruit=material('Tangerina',(.84,.152,.009),.445,coat=.14,sss=.34,scale=.006)
leaf=material('Folha',(.054,.133,.017),.46,sss=.58,scale=.002)
def grid(name,mat,box,points,closed=True):
    p=np.asarray(points);h,w=p.shape[:2]
    faces=[];uv=[]
    dist=np.linalg.norm(np.diff(p,axis=0),axis=2).mean(axis=1).cumsum()
    dist=np.r_[0.,dist/dist[-1]]
    cols=w if closed else w-1
    for j in range(h-1):
        for i in range(cols):
            corners=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            faces.append([b*w+a%w for a,b in corners])
            uv.extend([(a/cols,dist[b]) for a,b in corners])
    m=B.data.meshes.new(name);m.from_pydata(p.reshape(-1,3).tolist(),[],faces);m.materials.append(mat)
    m.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    x,y,dx,dy=box
    coords=np.array(uv)
    for key,data in [('Atlas',([x,y]+coords*[dx,dy])/1024),('Detail',coords)]:
        m.uv_layers.new(name=key).data.foreach_set('uv',data.astype('f').ravel())
    m.uv_layers.active=m.uv_layers['Detail']
    color=m.color_attributes.new('Base','FLOAT_COLOR','POINT')
    color.data.foreach_set('color',np.ones(len(m.vertices)*4,'f'))
    m.update()
    o=B.data.objects.new(name,m);o['localAtlas']=True;sc.collection.objects.link(o)
    return o
def spin(name,mat,box,x,y,profile,n=64,flutes=0):
    # Coordinates in mm. Close the axis with a tiny cylindrical core.
    if profile[-1]!=profile[0]:profile=profile+[profile[0]]
    def point(r,z,t):
        u=max(0,min(1,(z-12)/20,(218-z)/48))
        r=max(.025,r)+u*flutes*(.85*cos(24*t+.003*z)+.15*cos(48*t+.006*z))
        if mat==wax:z+=min(1,z/60)*(.87*sin(3*t)+.55*sin(7*t))*min(1,r/25)
        return (x+.001*r*cos(t),y+.001*r*sin(t),z0+.001*z)
    o=grid(name,mat,box,[[point(r,z,2*pi*i/n) for i in range(n)] for r,z in profile])
    # Weld the first and last ring while preserving the UV seam.
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0000001)
    bm.to_mesh(o.data);bm.free();o.data.update()
    return o
x,y=-1.054,2.82
spin('Garrafa',glass,(336,6,410,552),x,y,[(0,3),(46,3),(51,0),(55,0),(59,2),(61,7),(62,15),(62,150),(61,169),(58,185),(52,201),(44,213),(32,224),(25,233),(22,242),(21,258),(21,293),(22,296),(25,298),(25,305),(24,307),(22,308),(17,308),(16,306),(16,298),(17,291),(17,256),(18,239),(20,231),(27,222),(41,209),(49,197),(55,181),(57,167),(58,151),(58,19),(55,14),(49,12),(0,14)],192,1.32)
spin('Aro',gold,(755,5,258,52),x,y,[(20.8,261),(21.6,261),(21.8,262),(21.8,269),(21.6,270),(20.8,270)])
x,y=-1.056,2.516
spin('Castiçal',gold,(336,570,367,252),x,y,[(0,2),(44,2),(46,0),(55,0),(58,1),(59,3),(58.5,5),(56,6),(55,8),(51,9),(49,10),(32,12),(23,16),(18,20),(17,24),(19,25),(19,28),(16,30),(12,31),(10,35),(9,42),(8,66),(9,76),(13,78),(14,81),(13,84),(17,87),(32,90),(42,94),(46,98),(46,101),(44,102),(41,100),(38,98),(35,98),(35,113),(34,114),(32,114),(32,98),(0,98)],96)
spin('Vela',wax,(756,68,258,290),x,y,[(0,98),(31,98),(31.4,110),(31.5,211),(31,215),(29,217),(26,217.4),(20,216),(13,212),(7,211),(0,211)],80)
spin('Pavio',wick,(756,372,32,60),x,y,[(0,210),(1.2,210),(1.1,220),(.8,222),(0,222)],12)
x,y=-.927,2.663
spin('Taça',glaze,(336,834,367,180),x,y,[(0,5),(30,5),(31,1),(32,0),(37,0),(38,1),(38,5),(42,7),(51,11),(62,19),(70,28),(75,38),(76,43),(75,45),(73,45),(71,42),(68,34),(61,25),(54,19),(43,14),(32,11),(22,10),(0,10)],96)
spin('Filete',gold,(716,963,297,44),x,y,[(75.5,41),(76.1,41),(76.15,43),(75.6,44.5),(74.7,45.1),(73,45.25),(72,44.1),(73,43)],96)
spin('Fruta',fruit,(718,618,294,333),x,y,[(0,12),(7,10),(15,11),(24,14),(31,19),(38,26),(41,33),(42,40),(41.5,47),(39,54),(35,61),(30,66),(25,69),(19,71),(12,72),(8,71),(4,68),(0,67)],80)
spin('Caule',leaf,(801,373,40,58),x,y,[(0,67),(4,67),(4,70),(1.5,72),(1.25,79),(0,79)],16)
def blade(t,u):
    w=u*sin(pi*t)**.84*.015
    return x-.028*t-w*.92,y+.068*t-w*.38,z0+.075+.022*sin(t*pi)-.024*t*t+.32*abs(w)+.17*w
grid('Folha',leaf,(757,447,252,157),[[blade(t,u) for u in np.linspace(1,-1,11)] for t in np.linspace(.001,.999,28)],False)
(out/'local.json').write_text(json.dumps(rows,indent=2))
B.ops.wm.save_as_mainfile(filepath=str((out/'Casa.blend').resolve()),compress=True)
