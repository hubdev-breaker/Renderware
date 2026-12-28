"""Tests independent of Casa and its cameras. Exercise seams and subtexel bounds."""
import numpy as np
from radiance_atlas import compile_field, error

def sample(a,u,v):
    h,w=a.shape[:2]
    x=u*w-.5;y=np.clip(v*h-.5,0,h-1)
    i=np.floor(x).astype(int);j=np.floor(y).astype(int)
    t=(x-i)[:,None];r=(y-j)[:,None]
    def row(k):return a[k,i%w]*(1-t)+a[k,(i+1)%w]*t
    return row(j)*(1-r)+row(np.minimum(j+1,h-1))*r

rng=np.random.default_rng(310)
flat=np.full((3,4,24,48,3),88,'u1')
noise=rng.integers(0,256,(2,3,17,31,3),dtype='u1')
ramp=flat.copy()
ramp[:,:,:,:,:]=np.rint(100+35*np.cos(np.arange(48)*np.pi/24))[None,None,None,:,None]
ramp[:,1,0,0]=255;ramp[:,2,1,47]=0
for a in [flat,noise,ramp]:
    atlas,info=compile_field(a)
    n,l,h,w=info['shape']
    if a is flat:assert info['unique']==n and atlas.size<a.size/8
    if a is noise:assert info['unique']==n*l
    u,v=rng.random((2,2000));u[:4]=[0,1,0,1];v[:4]=[0,0,1,1]
    for key,(x,y,width,height) in zip(np.ndindex(n,l),info['rects']):
        src=a[key]
        tile=atlas[y:y+height,x:x+width]
        mean,peak=error(src.astype('f'),tile.astype('f'))
        actual=sample(atlas,(x+u*width)/atlas.shape[1],(y+np.clip(v*height,.5,height-.5))/atlas.shape[0])
        assert mean<=.5 and np.max(abs(sample(src,u,v)-actual))<=peak+1e-4 and peak<=8
    print(info['shape'],info['unique'],info['size'])
