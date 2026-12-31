import math
from contracts.assets import FINISHES

def numeric(row,n):
    return isinstance(row,list) and len(row)==n and all(type(k) in (int,float) and math.isfinite(k) for k in row)
def label(v):return isinstance(v,str) and bool(v.strip())


def validate_presentation(spec):
    if not label(spec.get('title')) or not isinstance(spec.get('views'),list) or not spec.get('views'):raise ValueError('A title and at least one camera are required')
    for v in spec['views']:
        if not isinstance(v,dict):raise ValueError('Invalid camera')
        pose=v.get('pose')
        if not label(v.get('label')) or not (numeric(pose,5) or (numeric(pose,8) and pose[5]>0)):
            raise ValueError('Invalid camera')
    nav=spec.get('navigation',{})
    if not isinstance(nav,dict):raise ValueError('Invalid navigation')
    if 'bounds' in nav:
        bounds=nav['bounds']
        if not numeric(bounds,6) or any(a>=b for a,b in zip(bounds[::2],bounds[1::2])):
            raise ValueError('Invalid bounds')
    for kind in ('boxes','ceilings'):
        for row in nav.get(kind,[]):
            if not numeric(row,5) or row[0]>row[1] or row[2]>row[3] or (kind=='boxes' and row[4]<0):
                raise ValueError('Invalid navigation primitive')
    route=nav.get('route',[])
    if route and (len(route)<2 or any(not numeric(r,6) for r in route) or route[0][0]!=0 or
                any(a[0]>=b[0] for a,b in zip(route,route[1:]))):
        raise ValueError('Route must start at 0 and increase strictly')


def validate(spec):
    if not isinstance(spec,dict) or not label(spec.get('source')):raise ValueError('Missing source')
    validate_presentation(spec)
    resources=spec.get('resources',{})
    if not isinstance(resources,dict) or set(resources)-{'local.json','lab.html'} or not all(map(label,resources.values())):
        raise ValueError('Invalid resources')
    render=spec.get('render',{})
    if not isinstance(render,dict) or set(render)-{'reflectionPlane','reflectionWallY','detail','triplanar','finishes','pigmentContrast'}:raise ValueError('Unknown render option')
    if not numeric([render.get('reflectionPlane',0),render.get('detail',0)],2) or not 0<=render.get('detail',0)<=2:
        raise ValueError('Invalid surface parameters')
    if 'reflectionWallY' in render and ('reflectionPlane' in render or not numeric([render['reflectionWallY']],1)):
        raise ValueError('Choose a single finite reflection plane')
    projection=render.get('triplanar',{})
    if not isinstance(projection,dict) or any(not isinstance(k,str) or not k.isascii() or not k.isdecimal() or len(k)>3 or str(int(k))!=k or int(k)>255 or not numeric([v],1) or not 0<v<=100 for k,v in projection.items()):
        raise ValueError('Invalid triplanar scale')
    contrast=render.get('pigmentContrast',{})
    if not isinstance(contrast,dict) or any(not isinstance(k,str) or not k.isascii() or not k.isdecimal() or len(k)>3 or str(int(k))!=k or int(k)>255 or not numeric([v],1) or not 0<=v<=1 for k,v in contrast.items()):
        raise ValueError('Invalid pigment contrast')
    recipes=render.get('finishes',{})
    if not isinstance(recipes,dict) or any(not isinstance(k,str) or not k.isdecimal() or len(k)>3 or str(int(k))!=k or int(k)>255 or v not in FINISHES for k,v in recipes.items()):
        raise ValueError('Invalid finish recipe')
    for gate in spec.get('portals',[]):
        if (not numeric(gate.get('edge'),2) or not isinstance(gate.get('group'),list)
            or not gate['group'] or not all(label(g) for g in gate['group'])):raise ValueError('Invalid portal')
    opts=spec.get('transport',{})
    if type(opts.get('unwrap',True))!=bool:raise ValueError('Invalid unwrap')
    if 'grid' in opts:
        g=opts['grid']
        if not numeric(g,2) or any(type(x)!=int or x<1 for x in g) or g[0]*g[1]>24:raise ValueError('Invalid grid')
    if not numeric([opts.get('height',.53)],1) or not 0<opts.get('height',.53)<1:raise ValueError('Invalid probe height')
    if 'localProbe' in opts and not numeric(opts['localProbe'],3):raise ValueError('Invalid local probe')
    if 'ambient' in opts and (not numeric(opts['ambient'],3) or min(opts['ambient'])<0):raise ValueError('Invalid radiance')
