"""Integrate a roughness pyramid in scene-linear light, before log encoding."""
from pathlib import Path
import ctypes as C
import numpy as np
out=Path('out')
W,H=256,128
# Equal steps in perceptual roughness above the mirror capture.
rough=np.linspace(.1,.8,8,dtype='f')
y,x=np.indices((H,W))+.5
a=(x/W-.5)*2*np.pi;b=(y/H-.5)*np.pi
dirs=np.ascontiguousarray(np.stack([np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)],-1),'f')
sky=np.load(out/'glossy.npy').reshape(H,4,W,4,3).mean((1,3))
sky=np.ascontiguousarray(sky,'f')
filtered=np.empty((len(rough),H,W,3),'f')
lib=C.CDLL(str(out/'radiance.so'));lib.prefilter.restype=None
lib.prefilter(W,H,1,C.c_void_p(dirs.ctypes.data),C.c_void_p(sky.ctypes.data),len(rough),C.c_void_p(rough.ctypes.data),C.c_void_p(filtered.ctypes.data))
assert np.isfinite(filtered).all()
np.save(out/'ggx.npy',filtered.reshape(4,2,H,W,3).transpose(0,2,1,3,4).reshape(512,512,3))
