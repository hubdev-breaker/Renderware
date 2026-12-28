"""Compile the scene constants into the same GLSL for the browser and GLES tests."""
import json
from pathlib import Path
profiles=json.loads(Path('profiles.json').read_text())

def compile_shader(mode,dense=False,adaptive=False):
    quality=profiles[mode]
    f=json.loads(Path('out/lighting.json').read_text())
    volume=json.loads(Path('out/volume.json').read_text())
    def val(x):
        if isinstance(x,list):return 'vec%d('%len(x)+','.join(map(val,x))+')'
        return str(float(x))
    def table(name,values):
        return 'const vec%d %s[%d]=vec%d[]('%(len(values[0]),name,len(values),len(values[0]))+','.join(map(val,values))+');'
    p=f['probes'];m=f['materials']
    defs=['const int count=%d;'%len(p),
        'const float bands[%d]=float[]('%len(m)+','.join(val(q['band']) for q in m)+');',
        table('origin',[q['p'] for q in p]),table('lower',[q['lo'] for q in p]),table('upper',[q['hi'] for q in p]),
        table('mapData',[[-1 if k=='gamma' and q.get('srgb') else q[k] for k in ('tile','gain','offset','gamma')] for q in m]),
        table('surface',[[q[k] for k in ('rough','F0','height','emit')] for q in m])]
    if adaptive:
        atlas=json.loads(Path('out/radiance.json').read_text())
        assert atlas['shape']==[len(p),f['levels'],f['height'],f['width']]
        defs.extend(['#define ADAPTIVE 1',table('region',atlas['rects']),
                     'const vec2 atlasSize='+val(atlas['size'])+';'])
    v=json.loads(Path('out/visibility.json').read_text())[str(quality['atlas'])]
    defs.append('#define CELL '+str(0 if dense else v['block']))
    defs.append('const ivec2 visibilitySize=ivec2(%d,%d);'%(v['width'],v['height']))
    for key,v in [('voxel',volume['cell']),('gridOrigin',volume['lo']),('gridDim',volume['dim']),('sunL',f['sun']['L']),('sunEnergy',f['sun']['energy']),
                  ('res',[f['width'],f['height']]),('levels',f['levels']),('encoding',f['logRange']),
                  ('sunRadius',f['sun']['angle']*.5)]:
        defs.append('const %s %s=%s;'%('vec%d'%len(v) if isinstance(v,list) else 'float',key,val(v)))
    # Derive the sparse XY lattice from the exported probe positions. Fill a
    # missing column with that row's closest available probe (narrow corridor).
    xs,ys=[sorted({q['p'][j] for q in p}) for j in (0,1)]
    cells=[]
    for y in ys:
        row=[i for i,q in enumerate(p) if q['p'][1]==y]
        cells.extend(min(row,key=lambda i:abs(p[i]['p'][0]-x)) for x in xs)
    def pitch(axis):
        d=axis[1]-axis[0]
        assert all(abs(a-b-d)<1e-5 for a,b in zip(axis[1:],axis))
        return d
    # The 3.4 directional model uses the exposed windows and ceiling panels.
    # Export the dominant pairs rather than embedding their positions.
    windows=sorted([a for a in f['area'] if a['normal'][0]>.95],key=lambda a:a['p'][1])
    panels=sorted([a for a in f['area'] if a['normal'][2]<-.99],key=lambda a:a['p'][1])
    assert len(windows)==len(panels)==3
    for name,pair in [('window',windows),('panel',panels)]:
        defs.append(table(name+'Pos',[a['p'] for a in pair]))
        defs.append(table(name+'Flux',[a['radiance'] for a in pair]))
        defs.append(table(name+'Size',[[sum(x*x for x in a[axis])**.5 for axis in ('u','v')] for a in pair]))
    defs.extend(['#define PROBES '+str(quality['probes']),
                 '#define STEPS '+str(quality['steps']),
                 'const ivec2 lattice=ivec2(%d,%d);'%(len(xs),len(ys)),
                 'const vec2 firstProbe='+val([xs[0],ys[0]])+';',
                 'const vec2 pitch='+val([pitch(xs),pitch(ys)])+';',
                 'const int probeID[%d]=int[]('%len(cells)+','.join(map(str,cells))+');'])
    return Path('room.frag').read_text().replace('// SCENE_DATA','\n'.join(defs))
