"""Generate solar visibility separately from diffuse transport."""
import ctypes as C,json,math
from pathlib import Path
from PIL import Image
import numpy as np
out=Path('out')
scene=json.loads((out/'scene.json').read_text())
sun=scene['sun']
lib=C.CDLL(str(out/'sunlight.so'))
lib.sunlight.argtypes=[C.c_int,C.c_int]+[C.c_void_p]*4+[C.c_float,C.c_void_p]
lib.sunlight.restype=None
V=np.fromfile(out/'mesh','<f4').reshape(-1,14)
F=np.fromfile(out/'index','<u4').reshape(-1,3)
cast=np.fromfile(out/'casters','u1')
assert len(cast)==len(F) and F.max()<len(V) and cast.any()
N=4096
light=np.array(sun['L'],'f')
mask=np.zeros((N,N),'u1')
lib.sunlight(N,len(F),V.ctypes.data,F.ctypes.data,cast.ctypes.data,light.ctypes.data,
             math.tan(sun['angle']/2),mask.ctypes.data)
# The imported glTF has its own packed region, outside the rectangular charts.
keep=V[:,13]!=10
F=F[keep[F[:,0]]]
assert np.all(keep[:keep.sum()])
V=V[keep]
# Every chart is rectangular with a reserved two-texel gutter.
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
uv,inv=np.unique(V[:,6:8],axis=0,return_inverse=True)
edges=inv.ravel()[F]
n=len(uv)
num,labels=connected_components(coo_matrix((np.ones(edges.size,'b'),
    (edges.ravel(),edges[:,[1,2,0]].ravel())),(n,n)),directed=False)
pix=np.rint(uv*N-.5).astype('i')
lo=np.full((num,2),N);hi=np.zeros_like(lo)
np.minimum.at(lo,labels,pix);np.maximum.at(hi,labels,pix)
for (x,y),(a,b) in zip(lo,hi):
    assert min(x,y)>=2 and max(a,b)<N-2
    mask[y-2:b+3,x-2:a+3]=np.pad(mask[y:b+1,x:a+1],2,mode='edge')
assert mask.max()==255 and np.any((mask>0)&(mask<255))
Image.fromarray(mask).save(out/'sun.png')
print('Partial visibility:',np.count_nonzero((mask>0)&(mask<255)))
