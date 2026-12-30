"""Raycast a material thickness and exit normal field in local atlas space."""
import bpy as B,numpy as np,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector
out=Path('out')
spec=json.loads(Path('scene.json').read_text())
if 'rig' in spec:
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
    from compiler.blender import rig
    rig.transform_meshes(B.context.scene,spec['rig'])
rows=json.loads((out/'local.json').read_text())
field=np.zeros((512,1024,4),'f')
stats={}
for obj in B.context.scene.objects:
    if not obj.get('localAtlas') or obj.get('receiver'):continue
    q=rows[obj.material_slots[0].material['slot']].get('principled',{})
    if not q.get('transmission'):continue
    m=obj.data;m.calc_loop_triangles()
    points=np.array([obj.matrix_world@v.co for v in m.vertices])
    triangles=np.array([t.vertices[:] for t in m.loop_triangles])
    tex=np.array([l.uv[:] for l in m.uv_layers['Atlas'].data])*[1024,512]-.5
    indices=np.array([t.loops[:] for t in m.loop_triangles])
    tree=BVHTree.FromPolygons(points,triangles,all_triangles=True)
    lengths=[];paths=[]
    for k,(p,uv) in enumerate(zip(points[triangles],tex[indices])):
        normal=np.cross(p[1]-p[0],p[2]-p[0]);normal/=max(np.linalg.norm(normal),1e-15)
        axis=Vector(-normal)
        a,b=np.ceil(uv.min(0)).astype(int);c,d=np.floor(uv.max(0)).astype(int)
        if a>c or b>d:continue
        y,x=np.mgrid[b:d+1,a:c+1]
        mat=np.column_stack((uv,np.ones(3)))
        if abs(np.linalg.det(mat))<1.e-10:continue
        weights=np.column_stack((x.ravel(),y.ravel(),np.ones(x.size)))@np.linalg.inv(mat)
        ok=weights.min(axis=1)>=-1.e-6
        for i,j,start in zip(x.ravel()[ok],y.ravel()[ok],weights[ok]@p):
            pos,n,idx,t=tree.ray_cast(Vector(start)+axis*.000001,axis,.1)
            if idx is None or n.dot(axis)<.01:continue
            # Continue across one air cavity. Only the medium contributes to optical depth.
            length=t+.000001
            other,n1,_,gap=tree.ray_cast(pos+axis*.00001,axis,.25)
            if other is not None and n1.dot(axis)<0:
                _,n2,_,far=tree.ray_cast(other+axis*.00001,axis,.1)
                if far is not None and n2.dot(axis)>0:length+=far+.00001
            field[j,i]=[length,*n];lengths.append(t+.000001);paths.append(length)
    print(obj.name,len(lengths),flush=True);assert len(lengths)
    mm=np.array(lengths)*1000
    optical=np.array(paths)*1000
    stats[obj.name]=dict(path_median_mm=float(np.median(optical)),path_constant_mae_mm=float(abs(optical-np.median(optical)).mean()),samples=len(mm),median_mm=float(np.median(mm)),p05_p95_mm=np.percentile(mm,[5,95]).tolist(),
                         mae_constant_median_mm=float(np.mean(abs(mm-np.median(mm)))))
np.save(out/'exit-field.npy',field)
(out/'thickness.json').write_text(json.dumps(stats,indent=2))
print(stats)
