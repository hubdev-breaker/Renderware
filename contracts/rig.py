"""Validate edits before launching Blender."""
import json,math
from pathlib import Path

def read(path,title):
    return validate(json.loads(Path(path).read_text()), title)

def validate(data,title):
    if not isinstance(data,dict):raise ValueError('Invalid rig')
    if type(data.get('version'))!=int or data.get('version') not in (1,2) or data.get('scene')!=title:raise ValueError('Rig belongs to a different scene or version')
    def check(a):return type(a) in (float,int) and math.isfinite(a) and abs(a)<=1e5
    for group,keys in [('lights',['p','u','v','radiance','normal']),('probes',['p','lo','hi'])]:
        items=data[group]
        if not isinstance(items,list) or len(items)>24:raise ValueError('Expected up to 24 entries')
        for q in items:
            if not all(isinstance(q[k],list) and len(q[k])==3 and all(map(check,q[k])) for k in keys):raise ValueError('Invalid vector')
            if group=='lights':
                if min(q['radiance'])<0 or not check(q['gain']) or not 0<=q['gain']<=6:raise ValueError('Invalid light')
                axes=[q[k] for k in ['u','v','normal']]
                if min(math.hypot(*v) for v in axes)<1e-5:raise ValueError('Degenerate area light')
                u,v,n=[[x/math.hypot(*a) for x in a] for a in axes]
                if abs(sum(a*b for a,b in zip(u,v)))>1e-4:raise ValueError('Invalid rectangle')
                facing=sum(n[i]*(v[i-2]*u[i-1]-v[i-1]*u[i-2]) for i in range(3))
                if facing<.9999:raise ValueError('Invalid light normal')
            else:
                if not check(q['radius']) or not 0<q['radius']<=100 or any(x>=y for x,y in zip(q['lo'],q['hi'])):raise ValueError('Invalid influence')
    objects=[] if data['version']==1 else data['objects']
    if not isinstance(objects,list):raise ValueError('Invalid object list')
    seen=set()
    for q in objects:
        name=q['name']
        if type(q.get('hidden',False))!=bool:raise ValueError('Invalid visibility')
        if not isinstance(name,str) or not name or name in seen:raise ValueError('Invalid object name')
        seen.add(name)
        for key in ['p','pivot','rotation','scale']:
            v=q[key]
            if not isinstance(v,list) or len(v)!=3 or not all(map(check,v)):raise ValueError('Invalid transform')
        if min(q['scale'])<.01 or max(q['scale'])>100:raise ValueError('Invalid scale')
    return {**data,'objects':objects}
