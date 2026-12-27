"""Compile the scene constants into the same GLSL for the browser and GLES tests."""
import json
from pathlib import Path
def compile_shader():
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
        table('mapData',[[q[k] for k in ('tile','gain','offset','gamma')] for q in m]),
        table('surface',[[q[k] for k in ('rough','F0','height','emit')] for q in m])]
    for key,v in [('voxel',volume['cell']),('gridOrigin',volume['lo']),('gridDim',volume['dim']),('sunL',f['sun']['L']),('sunEnergy',f['sun']['energy']),
                  ('res',[f['width'],f['height']]),('levels',f['levels']),('encoding',f['logRange']),
                  ('sunRadius',f['sun']['angle']*.5)]:
        defs.append('const %s %s=%s;'%('vec%d'%len(v) if isinstance(v,list) else 'float',key,val(v)))
    return Path('room.frag').read_text().replace('// SCENE_DATA','\n'.join(defs))
