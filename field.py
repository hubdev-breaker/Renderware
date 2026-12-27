"""Compile outgoing radiance at probe hits, then integrate reflection lobes in linear HDR."""
from pathlib import Path
from PIL import Image
import ctypes as C,json,numpy as np
root=Path('out')
scene=json.loads((root/'scene.json').read_text())
M=scene['materials'];probes=scene['probes'];w,h=scene['width'],scene['height']
lib=C.CDLL(str(root/'radiance.so'))
V=np.fromfile(root/'mesh','<f4').reshape(-1,14)
F=np.fromfile(root/'index','<u4').reshape(-1,3)
cast=np.fromfile(root/'casters','u1').astype(bool)
def unit(x):return x/np.linalg.norm(x)
L=unit(np.array(scene['sun']['L']))
axes=np.eye(3)
X=unit(np.cross(L,axes[np.argmin(abs(L))]));Y=np.cross(L,X)
mat=np.array([X,Y,L]);q=V[:,:3]@mat.T
a,b=q.min(0)-.04,q.max(0)+.04
S=1024
tris=np.ascontiguousarray(((q-a)/(b-a)*[S,S,1])[F[cast]],'f')
z=np.zeros((S,S),'f')
lib.raster.restype=None
lib.raster(S,len(tris),C.c_void_p(tris.ctypes.data),C.c_void_p(z.ctypes.data))
shadow=np.rint(z*65535).astype('u2')
Image.fromarray(np.stack([shadow>>8,shadow&255,np.zeros_like(shadow)],axis=-1).astype('u1')).save(root/'shadow.png')
scene['shadow']=np.c_[mat/(b-a)[:,None],-a/(b-a)].tolist()
scene['bias']=float(np.linalg.norm((b-a)[:2])/S/(b-a)[2])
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
def img(s):return np.asarray(Image.open(root/s).convert('RGB'))
E=2**(5*sample(img('light.png'),attr[:,:,6:8]))-1.
radiance=np.zeros_like(E)
for i,m in enumerate(M):
    take=(a[:,:,13]==i)&(ids>=0)
    detail=attr[take,8:10]*[1,-1]
    tex=sample(img('t%d.jpg'%m['tile']),detail)
    if m['gamma']:color=tex**m['gamma']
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
levels=6
rough=np.linspace(0,1,levels,dtype='f')
R=np.ascontiguousarray(radiance.transpose(1,0,2),'f')
assert len(probes)<=24 and np.isfinite(R).all()
filtered=np.empty((len(probes),levels,h,w,3),'f')
lib.prefilter.restype=None
lib.prefilter(w,h,len(probes),C.c_void_p(dirs.ctypes.data),C.c_void_p(R.ctypes.data),levels,C.c_void_p(rough.ctypes.data),C.c_void_p(filtered.ctypes.data))
assert np.isfinite(filtered).all()
atlas=np.pad(filtered,[(0,0),(0,0),(0,0),(1,1),(0,0)],mode='wrap').transpose(0,2,1,3,4).reshape(-1,levels*(w+2),3)
scene['logRange']=float(np.ceil(np.log2(1+atlas.max()*16)))
scene['levels']=levels
encoded=np.log2(1+atlas*16)/scene['logRange']
Image.fromarray(np.rint(encoded*255).astype('u1')).save(root/'field.png')
(root/'lighting.json').write_text(json.dumps(scene,indent=2))
print('Probes',len(probes),'peak',atlas.max(),'average',atlas.mean(),'dimensions',atlas.shape)
