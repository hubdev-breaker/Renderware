"""Local geometry for specular visibility. No semantic labels or named props."""
from pathlib import Path
import numpy as np,json
from scipy.ndimage import distance_transform_edt
from PIL import Image
out=Path('out')
v=np.fromfile(out/'mesh','<f4').reshape(-1,14)
faces=np.fromfile(out/'index','<u4').reshape(-1,3)
P=v[:,:3];t=P[faces[(np.fromfile(out/'casters','u1')&1).astype(bool)]]
cell=max(.042,float(np.max(np.ptp(P,axis=0)))/210)
lo=P.min(0)-cell*2
dim=(((P.max(0)-lo)/cell/4).astype(int)+1)*4+4
X,Y,Z=dim
grid=np.zeros((Z,Y,X),bool)
from compiler.geometry.voxel import stamp
stamp(t,grid,lo,cell)
d=distance_transform_edt(~grid) if grid.any() else np.full_like(grid,32,dtype='f')
data=np.clip(np.rint(d*8),0,255).astype('u1')
# Fold depth slices into rows, so all image dimensions fit WebGL 2.
xpack=min((i for i in range(1,4096//X+1) if Y*((Z+i-1)//i)<=4096),
          key=lambda i:max(i*X,Y*((Z+i-1)//i)))
assert X*xpack<=4096 and Y*((Z+xpack-1)//xpack)<=4096
planes=np.pad(data,((0,(-Z)%xpack),(0,0),(0,0))).reshape(-1,xpack,Y,X).transpose(0,2,1,3).reshape(-1,xpack*X)
Image.fromarray(planes).save(out/'distance.png')
(out/'volume.json').write_text(json.dumps(dict(pack=xpack,lo=lo.tolist(),cell=cell,dim=dim.tolist())))
print('Volume',dim,cell)
