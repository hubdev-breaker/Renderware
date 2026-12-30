"""Include glossy-visible area emitters missing from the panoramic camera pass."""
import bpy as B,numpy as np,json
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from pathlib import Path
out=Path('out')
p=Vector(json.loads(Path('scene.json').read_text())['transport']['localProbe'])
v=np.fromfile(out/'mesh','<f4').reshape(-1,14)
f=np.fromfile(out/'index','<u4').reshape(-1,3)
local=json.loads((out/'local-draws.json').read_text())
geometry=json.loads((out/'geometry.json').read_text())
faces=[];offset=0
for name,count in geometry.items():
    if name not in local and B.data.objects[name].visible_shadow:faces.extend(f[offset:offset+count].tolist())
    offset+=count
tree=BVHTree.FromPolygons(v[:,:3].tolist(),faces,all_triangles=True)
sky=np.load(out/'sky.npy')
y,x=np.indices(sky.shape[:2])+.5
a=(x/sky.shape[1]-.5)*2*np.pi;b=(y/sky.shape[0]-.5)*np.pi
rays=np.stack((np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)),axis=-1)
for light in json.loads((out/'lighting.json').read_text())['area']:
    n=np.array(light['normal'])
    d=np.array(light['p'])-p
    if d@n>=0:continue
    t=(n@d)/np.minimum(-1.e-6,rays@n)
    q=rays*t[:,:,None]-d
    mask=t<30
    for key in ['u','v']:
        e=np.array(light[key])
        mask &= abs(q@e)<e@e
    hits=0
    for j,i in zip(*np.where(mask)):
        if tree.ray_cast(p,Vector(rays[j,i]),float(t[j,i]))[0] is None:
            sky[j,i]+=light['radiance'];hits+=1
    print(light['p'],hits)
np.save(out/'glossy.npy',sky)
