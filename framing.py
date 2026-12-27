"""Project exported geometry into the two reference frames, including lens shift.
Targets are manually read, approximate bounds in the 1536 x 1024 reference images.
This measures layout only. For a partially hidden mesh include only visible sides.
"""
from pathlib import Path
import json, math
import numpy as np
bounds={
    'hall':{
        'Portal':[732,214,970,604],
        'Consola':[30,549,486,None],
        'Oliveira - corredor':[95,326,347,600],
        'Quadro - corredor':[1246,5,1394,338]},
    'room':{
        'Porta':[None,None,175,None],
        'Poltrona':[283,422,611,729],
        'Mesa':[200,554,366,788],
        'Tapete':[None,611,808,855],
        'Estante':[745,375,1111,583],
        'Oliveira - sala':[719,266,836,377],
        'Quadro - sala':[843,171,1062,337]}}
out=Path('out')
views=json.loads(Path('views.json').read_text())
points=np.fromfile(out/'mesh','<f4').reshape(-1,14)[:,:3]
index=np.fromfile(out/'index','<u4').reshape(-1,3)
meshes={}
start=0
for obj,n in json.loads((out/'geometry.json').read_text()).items():
    meshes[obj]=points[np.unique(index[start:start+n])]
    start+=n
assert start==len(index)
report={}
for view,objects in bounds.items():
    x,y,z,a,b,f,cx,cy=views[view]
    assert b==0
    c,s=math.cos(a),math.sin(a)
    report[view]={}
    for obj,ref in objects.items():
        pts=meshes[obj]
        if obj=='Portal':pts=pts[pts[:,2]<2.30]  # exclude the wall and ceiling above the casing
        X,Y,Z=(pts-[x,y,z]).T
        depth=Y*c+X*s
        assert depth.min()>0
        u=cx+f*(X*c-Y*s)/depth
        v=cy-f*Z/depth
        rect=[round(float(t)) for t in [u.min(),v.min(),u.max(),v.max()]]
        delta=[p-q if q is not None else None for p,q in zip(rect,ref)]
        print(view,obj,ref,rect,delta)
        report[view][obj]=dict(reference_approx=ref,projected=rect,offset_px=delta)
(out/'framing.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
