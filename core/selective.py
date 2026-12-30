"""Resolve transport dependencies against an already verified cache."""
import json,math
from pathlib import Path

def plan(out,rig):
    if rig['objects']:return dict(kind='geometry')
    base=json.loads((out/'lighting.json').read_text())
    lights=rig['lights']
    def same(a,b):
        return b['gain']==1 and all(a[k]==b[k] for k in ('p','u','v','normal','radiance'))
    if len(lights)!=len(base['area']) or not all(same(a,b) for a,b in zip(base['area'],lights)):
        return dict(kind='lights')
    old=base['probes']
    rows=rig['probes']
    # Parallax extents and radius affect lookup only. A capture is indexed by
    # its origin and the verified scene, never by a user supplied array index.
    source={tuple(p['p']):i for i,p in enumerate(old)}
    mapping=[source.get(tuple(p['p']),-1) for p in rows]
    fresh=[j for j,i in enumerate(mapping) if i<0]
    def identical(a,b):
        radius=a.get('radius',max(1.,.68*math.dist(a['lo'],a['hi'])))
        return all(a[k]==b[k] for k in ('p','lo','hi')) and math.isclose(radius,b['radius'],abs_tol=1e-10)
    if len(rows)==len(old) and all(identical(a,b) for a,b in zip(old,rows)):
        return dict(kind='unchanged')
    return dict(kind='probes',mapping=mapping,fresh=fresh)

def merge(out,spec):
    import numpy as np
    from PIL import Image
    plan=spec['work']
    meta=json.loads((out/'lighting.json').read_text())
    rows=spec['visorRig']['probes']
    h=meta['height']
    original=np.asarray(Image.open(out/'field.png').convert('RGB'))
    tiles=[]
    if plan['fresh']:
        new=np.asarray(Image.open(out/'fresh.png').convert('RGB'))
        if new.shape[1]!=original.shape[1]:raise ValueError('Probe layouts differ')
    for j,i in enumerate(plan['mapping']):
        if i<0:
            f=plan['fresh'].index(j);tiles.append(new[f*h:(f+1)*h])
        else:tiles.append(original[i*h:(i+1)*h])
    # WebGL still requires a valid sampler and a nonempty static array.
    meta['probes']=rows or meta['probes'][:1]
    meta['customCount']=len(rows)
    Image.fromarray(np.concatenate(tiles) if tiles else original[:h]).save(out/'field.png')
    (out/'lighting.json').write_text(json.dumps(meta,indent=2))
