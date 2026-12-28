"""Find loose parts in a static Blender scene, using triangle contact and a small tolerance."""
from mathutils.bvhtree import BVHTree
import bpy, numpy as np,json,sys,os
from pathlib import Path
from collections import Counter
# A component is a connected island of face vertices. Contact is measured in metres.
eps=.001
parts=[]
for o in bpy.context.scene.objects:
    if o.type!='MESH':continue
    m=o.data
    m.calc_loop_triangles()
    x=np.empty(3*len(m.vertices),'f');m.vertices.foreach_get('co',x)
    w=np.array(o.matrix_world)
    x=x.reshape(-1,3)@w[:3,:3].T+w[:3,3]
    tri=np.empty(3*len(m.loop_triangles),'i');m.loop_triangles.foreach_get('vertices',tri)
    tri=tri.reshape(-1,3)
    roots=list(range(len(x)))
    def root(i):
        while i!=roots[i]:roots[i]=roots[roots[i]];i=roots[i]
        return i
    for a,b,c in tri:
        r=root(a);roots[root(b)]=r;roots[root(c)]=r
    islands={}
    for i,t in enumerate(tri):islands.setdefault(root(t[0]),[]).append(i)
    for rows in islands.values():
        ids,idx=np.unique(tri[rows],return_inverse=True)
        p=x[ids];t=idx.reshape(-1,3)
        name=o.material_slots[m.loop_triangles[rows[0]].material_index].name
        parts.append((o.name,name,p,t,p.min(0),p.max(0),BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)))
L=np.array([v[4] for v in parts]);H=np.array([v[5] for v in parts])
parent=list(range(len(parts)))
def find(i):
    while i!=parent[i]:parent[i]=parent[parent[i]];i=parent[i]
    return i
for i,(_,_,p,t,lo,hi,bvh) in enumerate(parts):
    near=np.nonzero(np.all((L[:i]<=hi+eps)&(H[:i]>=lo-eps),axis=1))[0]
    for j in near:
        if find(i)==find(j):continue
        q=parts[j]
        if (bvh.overlap(q[6]) or any(q[6].find_nearest(v,eps)[0] is not None for v in p) or
            any(bvh.find_nearest(v,eps)[0] is not None for v in q[2])):
            parent[find(j)]=find(i)
groups={}
for i in range(len(parts)):groups.setdefault(find(i),[]).append(i)
out=[]
for g in sorted(groups.values(),key=len,reverse=True):
    a=L[g].min(0);b=H[g].max(0)
    out.append(dict(pieces=len(g),names=dict(Counter(parts[i][0] for i in g)),materials=dict(Counter(parts[i][1] for i in g)),center=np.round((a+b)/2,4).tolist(),span=np.round(b-a,4).tolist()))
print('Connected groups',len(out),'parts',len(parts))
Path(os.getenv('CONTACTS','contacts.json')).write_text(json.dumps(dict(tolerance_mm=1000*eps,parts=len(parts),components=out),ensure_ascii=False,indent=2))

if len(out)!=1:raise RuntimeError("See the contact report for detached components")
