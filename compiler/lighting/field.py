"""Compile outgoing radiance at probe hits, then integrate reflection lobes in linear HDR."""
from pathlib import Path
from PIL import Image
import ctypes as C,json,numpy as np
root=Path('out')
partial=json.loads(Path('scene.json').read_text()).get('work',{}).get('kind')=='probes'
if partial:
    from compiler.materials.layers import prepare
    prepare()
    cached=json.loads((root/'lighting.json').read_text())
scene=json.loads((root/'scene.json').read_text())
M=scene['materials'];probes=scene['probes'];w,h=scene['width'],scene['height']
lib=C.CDLL(str(root/'radiance.so'))
V=np.fromfile(root/'mesh','<f4').reshape(-1,14)
F=np.fromfile(root/'index','<u4').reshape(-1,3)
cast=(np.fromfile(root/'casters','u1')&1).astype(bool)
# Reconstruct the surface hit using the exported loop attributes.
hits=np.load(root/'hits.npz')
dirs=hits['directions'];D=hits['distance'];ids=hits['ids']
A=np.array([p['p'] for p in probes])[:,None,:]
points=A+dirs[None,:,:]*D[:,:,None]
def dot(x,y):return np.sum(x*y,axis=-1)
a,b,c=[V[F[ids,j]] for j in range(3)]
e=b[:,:,:3]-a[:,:,:3];f=c[:,:,:3]-a[:,:,:3];p=points-a[:,:,:3]
n=np.cross(e,f);den=np.maximum(dot(n,n),1e-30)
u=dot(np.cross(p,f),n)/den;v=dot(np.cross(e,p),n)/den
attr=a+(b-a)*u[:,:,None]+(c-a)*v[:,:,None]
def sample(img,uv):
    y,x=img.shape[:2];return img[(uv[...,1]*y).astype(int)%y,(uv[...,0]*x).astype(int)%x]/255.
from functools import lru_cache
@lru_cache(maxsize=2)
def img(s):return np.asarray(Image.open(root/s).convert('RGB'))
scene['curve']=cached.get('curve',1) if partial else 32
E=(2**((10 if scene['curve']==32 else 5)*sample(img('light.png'),attr[:,:,6:8]))-1.)/scene['curve']
radiance=np.zeros_like(E)
radiance[ids<0]=scene['ambient']
for i,m in enumerate(M):
    take=(a[:,:,13]==i)&(ids>=0)
    detail=attr[take,8:10]*[1,-1]
    if not take.any():continue
    tex=sample(img('layer%d.png'%m['tile']),detail)
    if 'emission' in m:color=np.array(m['emission'])
    elif 'principled' in m:
        q=m['principled']
        color=np.array(q['color'])*(1-q['transmission'])*(1-q['metal'])
        if 'tile' in q:color=color*(np.where(tex<=.04045,tex/12.92,((tex+.055)/1.055)**2.4) if q['srgb'] else tex)
    elif m.get('srgb'):color=np.where(tex<=.04045,tex/12.92,((tex+.055)/1.055)**2.4)
    elif m['gamma']:color=tex**m['gamma']
    else:
        k=tex@[.2126,.7152,.0722]*m['gain']+m['offset']
        color=(attr[take,10:13]/255.)**2*np.maximum(k[:,None],0)
    radiance[take]=color*(m['emit'] or E[take])
# Rectangular emitters are not directly visible to a camera ray in Cycles,
# but their solid angle is part of the glossy incident radiance field.
for light in scene['area']:
    normal=np.array(light['normal']);d=dirs@normal
    distance=dot(light['p']-A,normal)/np.minimum(-1.e-9,d)
    q=A+distance[:,:,None]*dirs-light['p']
    take=(d<0)&(distance>0)&((distance<D)|(~cast[ids]))
    for axis in ('u','v'):
        t=np.array(light[axis]);take&=np.abs(dot(q,t))<=dot(t,t)
    radiance[take]+=light['radiance']
# Tabulate GGX reflection integrals in a single atlas, padding azimuth for wrapping.
# The exported surfaces have constant roughness. Integrate each actual
# GGX lobe once to avoid an approximation and a second sample per probe.
rough=np.unique(np.array([m['rough'] for m in M if not m['emit']],dtype='f'))
if not len(rough):rough=np.array([.5],'f')
if len(rough)>20:rough=np.linspace(.01,1,20,dtype='f')
levels=len(rough)
assert levels*(w+2)<=4096
for m in M:m['band']=0 if m['emit'] else int(np.argmin(abs(rough-m['rough'])))
R=np.ascontiguousarray(radiance.transpose(1,0,2),'f')
assert len(probes)<=24 and np.isfinite(R).all()
filtered=np.empty((len(probes),levels,h,w,3),'f')
lib.prefilter.restype=None
lib.prefilter(w,h,len(probes),C.c_void_p(dirs.ctypes.data),C.c_void_p(R.ctypes.data),levels,C.c_void_p(rough.ctypes.data),C.c_void_p(filtered.ctypes.data))
assert np.isfinite(filtered).all()
atlas=np.pad(filtered,[(0,0),(0,0),(0,0),(1,1),(0,0)],mode='wrap').transpose(0,2,1,3,4).reshape(-1,levels*(w+2),3)
scene['logRange']=max(1.,float(np.ceil(np.log2(1+atlas.max()*16))))
if partial:
    if levels!=cached['levels']:raise ValueError('Changed roughness layout requires full bake')
    if scene['logRange']>cached['logRange']:raise ValueError('Capture exceeds cached dynamic range. Bake without --selective.')
    scene['logRange']=cached['logRange']
scene['levels']=levels
encoded=np.log2(1+atlas*16)/scene['logRange']
Image.fromarray(np.rint(encoded*255).astype('u1')).save(root/('fresh.png' if partial else 'field.png'))
if not partial:(root/'lighting.json').write_text(json.dumps(scene,indent=2))
print('Probes',len(probes),'peak',atlas.max(),'average',atlas.mean(),'dimensions',atlas.shape)
