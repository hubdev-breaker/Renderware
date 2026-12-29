"""Surface grids, profile sweeps and chart packing for the salon."""
import numpy as np
from numpy import sin,cos,pi,sqrt
from mathutils import Euler
from pathlib import Path
import bpy as b, json, math, random
random.seed(31)
scene=b.context.scene
b.ops.wm.read_factory_settings(use_empty=True)
scene=b.context.scene
scene.render.engine='CYCLES'
scene.cycles.max_bounces=6
scene.cycles.diffuse_bounces=4
scene.cycles.sample_clamp_indirect=6
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.world=b.data.worlds.new('Opal')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.43,.49,.65,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.32
scene.render.resolution_percentage=100
scene.render.resolution_x=1536;scene.render.resolution_y=1143
scene.render.image_settings.file_format='PNG'
lib={}
tiles={}
def finish(name,color,r=.6,metal=0,texture=None,emission=0,coat=0):
    m=b.data.materials.new(name);m.use_nodes=True;lib[name]=m
    nodes=m.node_tree.nodes;link=m.node_tree.links.new
    shader=nodes.get('Principled BSDF')
    if emission:
        shader=nodes.new('ShaderNodeEmission')
        shader.inputs['Color'].default_value=(*color,1)
        shader.inputs['Strength'].default_value=emission
        link(shader.outputs[0],nodes.get('Material Output').inputs[0])
        return name
    for field,v in [('Base Color',(*color,1)),('Roughness',r),('Metallic',metal),('Coat Weight',coat),('Coat Roughness',.18)]:
        shader.inputs[field].default_value=v
    if texture is not None:
        tile=nodes.new('ShaderNodeTexImage');tile.image=plate
        uv=nodes.new('ShaderNodeUVMap');uv.uv_map='Detail'
        link(uv.outputs[0],tile.inputs[0]);link(tile.outputs[0],shader.inputs[0])
        tiles[name]=texture
        if texture in (0,1):
            bump=nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.001
            bump.inputs['Strength'].default_value=.24
            link(tile.outputs[0],bump.inputs['Height']);link(bump.outputs[0],shader.inputs['Normal'])
    return name
plate=b.data.images.load(str(Path('finishes.png').resolve()))
plate.pack()
groups={}
def group(label,pos=(0,0,0),yaw=0):
    global offset,rot,current
    current=groups.setdefault(label,[])
    offset=np.array(pos);rot=np.array(Euler((0,0,yaw)).to_matrix())
def matrix(r):return np.array(Euler(tuple(r)).to_matrix())
def grid(mat,points,loop=False,reverse=False,detail=None,weight=1):
    p=np.asarray(points)@rot.T+offset
    rows,cols=p.shape[:2]
    uu,vv=np.meshgrid(np.linspace(0,1,cols),np.linspace(0,1,rows))
    uv=np.stack((uu,vv),-1)
    tex=uv.copy() if detail is None else np.array(detail)
    if mat in tiles:
        tile=tiles[mat]
        tex=tex*.488+.006+[.5*(tile%2),.5*(tile<2)]
    w,h=[np.linalg.norm(np.diff(p,axis=i),axis=-1).sum(axis=i).mean() for i in [1,0]]
    if mat in ['Aurum','Filigree','Shade trim','Bronze']:weight*=.27
    if mat in ['Onyx','Satin']:weight*=.7
    ind=np.arange(rows*cols).reshape(rows,cols)
    if loop:ind[:,-1]=ind[:,0]
    idx=np.stack([ind[:-1,:-1],ind[:-1,1:],ind[1:,1:],ind[1:,:-1]],-1).reshape(-1,4)
    corners=idx.copy()
    if loop:corners.reshape(rows-1,cols-1,4)[:,-1,1:3]+=cols-1
    if reverse:idx=idx[:,::-1];corners=corners[:,::-1]
    current.append([mat,p.reshape(-1,3),idx,uv.reshape(-1,2)[corners],tex.reshape(-1,2)[corners],w*weight,h*weight])
def axes(n,m):return np.meshgrid(np.linspace(0,1,n+1),np.linspace(0,1,m+1))
def xyz(*v):return np.stack(np.broadcast_arrays(*v),-1)
def signed(x,p):return np.sign(x)*abs(x)**p
def patch(mat,c,x,y,weight=1,flip=False):
    u,v=axes(1,1)
    grid(mat,c+(u[...,None]-.5)*np.array(x)+(v[...,None]-.5)*np.array(y),reverse=flip,weight=weight)
def box(mat,c,d,weight=.8):
    x,y,z=np.diag(d)
    for a,u,v in [(x,y,z),(y,z,x),(z,x,y)]:
        for s in [-1,1]:patch(mat,c+s*a/2,u*s,v,weight)
def oval(mat,c,d,ex=1,r=(0,0,0),n=20,m=12,weight=.75,puff=0):
    u,v=axes(n,m);a=2*pi*u;t=(v-.5)*pi
    if puff and d[0]>.35:
        vline=np.r_[np.linspace(0,.33,9),.38,.407,.427,.442,.457,.477,.51,np.linspace(.55,1.,11)]
        t=np.arcsin(signed(np.r_[-vline[:0:-1],vline],1/ex))[:,None]+0*u
    cr=signed(cos(t),ex)
    x=cr*signed(cos(a),ex);y=cr*signed(sin(a),ex);z=signed(sin(t),ex)
    if puff:
        y*=1+puff*(.068*sin(25*x+3*z+2*c[0])*abs(z)**6+.055*sin(17*z+5*x)*abs(x)**8-.06*(x*x+z*z))
        z+=puff*(.055*sin(3*x+1+c[0]*4)*np.maximum(z,0)**3+.012*sin(17*x+2*y)*np.maximum(z,0)**7)
        if d[0]>.35:
            crease=abs(z)-.442+.009*cos(x*4)
            y+=np.maximum(-y,0)**5*(.071*np.exp(-(crease/.019)**2)+.043*np.exp(-(crease/.088)**2))
    uv=xyz(x*.48+.5,z*.48+.5) if mat in tiles else None
    grid(mat,c+xyz(x,y,z)*d@matrix(r).T,True,detail=uv,weight=weight)
def lathe(mat,c,profile,n=30,rib=0,weight=.8):
    a=np.linspace(0,2*pi,n+1)[None,:];radius,z=np.array(profile).T
    radius=radius[:,None]*(1+rib*cos(12*a))
    grid(mat,c+xyz(radius*cos(a),radius*sin(a),z[:,None]),True,weight=weight)
def cubic(nodes,n=12):
    t=np.linspace(0,1,n+1)[:,None]
    a,b,c,d=np.array(nodes)
    return a*(1-t)**3+3*b*t*(1-t)**2+3*c*t*t*(1-t)+d*t**3
def tube(mat,path,r,n=8,pleat=0,weight=.5):
    p=np.asarray(path,dtype=float)
    def norm(a):return a/np.maximum(1e-10,np.linalg.norm(a,axis=-1,keepdims=True))
    d=norm(np.gradient(p,axis=0))
    axis=np.eye(3)[np.argmin(abs(d).max(0))]
    x=norm(np.cross(d,axis))
    y=np.cross(d,x)
    a=np.linspace(0,2*pi,n+1)[None,:,None]
    radius=np.broadcast_to(r,(len(p),))[:,None,None]
    grid(mat,p[:,None,:]+radius*(1+pleat*cos(10*a))*(x[:,None,:]*cos(a)+y[:,None,:]*sin(a)),True,weight=weight)
def circle(mat,c,r,t,n=48):tube(mat,c+np.array([(r*cos(a),r*sin(a),0) for a in np.linspace(0,2*pi,n+1)]),t)
def assemble():
    charts=[c for g in groups.values() for c in g]
    def place(s):
        x=y=row=0
        for c in sorted(charts,key=lambda c:-min(c[5],c[6])):
            w,h=[max(3,int(s*k)) for k in c[5:7]]
            if h>w:w,h=h,w
            if w>4088:return False
            if x+w+8>4096:x=0;y+=row;row=0
            if y+h+8>4096:return False
            c[7:]=[np.array([x+4.5,y+4.5]),np.array([w-1,h-1])]
            x+=w+8;row=max(row,h+8)
        return True
    s=260
    while not place(s):s-=2
    print('Packing',s,len(charts),flush=True)
    for name,charts in groups.items():
        m=b.data.meshes.new(name)
        obj=b.data.objects.new(name,m);scene.collection.objects.link(obj)
        faces=[];pos=[];attrs=[];uv=[];detail=[];mats=[];base=0
        for mat,p,idx,st,tex,w,h,low,scale in charts:
            if mat not in mats:mats.append(mat);m.materials.append(lib[mat])
            pos.append(p);faces.append(idx+base);base+=len(p)
            attrs.extend([mats.index(mat)]*len(idx))
            uv.append(((st if w>=h else st[...,::-1])*scale+low)/4096)
            detail.append(tex)
        m.vertices.add(base);m.vertices.foreach_set('co',np.vstack(pos).astype('f').ravel())
        m.loops.add(len(attrs)*4);m.loops.foreach_set('vertex_index',np.vstack(faces).astype('i').ravel())
        m.polygons.add(len(attrs));m.polygons.foreach_set('loop_start',np.arange(len(attrs),dtype='i')*4)
        m.polygons.foreach_set('material_index',np.array(attrs,'i'))
        m.polygons.foreach_set('use_smooth',np.ones(len(attrs),bool))
        m.update()
        for key,values in [('Detail',detail),('Atlas',uv)]:
            layer=m.uv_layers.new(name=key,do_init=False)
            layer.data.foreach_set('uv',np.vstack(values).astype('f').ravel())
        m.uv_layers.active=m.uv_layers['Atlas']
        if name=='Verrière':obj.visible_shadow=False
    scene.render.image_settings.color_mode='RGB'
def light(name,p,target,power,rgb,width,height):
    l=b.data.lights.new(name,'AREA');o=b.data.objects.new(name,l);scene.collection.objects.link(o)
    l.shape='RECTANGLE';l.size=width;l.size_y=height;l.energy=power;l.color=rgb
    o.location=p;o.rotation_euler=(Vector(target)-Vector(p)).to_track_quat('-Z','Y').to_euler()
from mathutils import Vector
def camera(pose):
    x,y,z,a,t,f,cx,cy=pose
    if not scene.camera:
        d=b.data.cameras.new('Lens')
        scene.camera=b.data.objects.new('Lens',d);scene.collection.objects.link(scene.camera)
    o=scene.camera;o.location=(x,y,z);o.rotation_euler=(pi/2+t,0,-a)
    o.data.lens=f*36/1536;o.data.shift_x=(768-cx)/1536;o.data.shift_y=(cy-512)/1536
