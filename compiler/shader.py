"""Compile the scene constants into the same GLSL for the browser and GLES tests."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SHADERS=ROOT/'compiler/shaders'

def profile_settings(full,half):
    defaults=json.loads((ROOT/'contracts/profiles.json').read_text())
    return {k:dict(v,atlas=half if v['small'] else full) for k,v in defaults.items()}

def options(code):
    render=json.loads(Path('scene.json').read_text()).get('render',{})
    defines=[]
    if 'reflectionPlane' in render:defines.append('#define PLANE_Z '+str(float(render['reflectionPlane'])))
    if 'reflectionWallY' in render:
        # Reuse the planar shader in a right-handed (X,Z,-Y) frame.
        defines.extend(['#define WALL_Y', '#define PLANE_Z '+str(-float(render['reflectionWallY']))])
    if render.get('detail'):defines.append('#define GRAIN_GAIN '+str(float(render['detail'])))
    return code.replace('// OPTIONS','\n'.join(defines))

def compile_shader(quality,f,m,dense=False,adaptive=False):
    volume=json.loads(Path('out/volume.json').read_text())
    def val(x):
        if isinstance(x,list):return 'vec%d('%len(x)+','.join(map(val,x))+')'
        return str(float(x))
    def table(name,values):
        return 'const vec%d %s[%d]=vec%d[]('%(len(values[0]),name,len(values),len(values[0]))+','.join(map(val,values))+');'
    p=f['probes']
    defs=['const int count=%d;'%len(p),
        'const float bands[%d]=float[]('%len(m)+','.join(val(q['band']) for q in m)+');',
        table('origin',[q['p'] for q in p]),table('lower',[q['lo'] for q in p]),table('upper',[q['hi'] for q in p]),
        table('mapData',[[-1 if k=='gamma' and q.get('srgb') else q[k] for k in ('tile','gain','offset','gamma')] for q in m]),
        table('surface',[[q[k] for k in ('rough','F0','height','emit')] for q in m])]
    defs.append(table('detailMaps',[[q.get('rmTile',-1),q.get('normalTile',-1)] for q in m]))
    from compiler.materials.finishes import detail_table
    defs.append(table('detailLayer',detail_table(m)))
    projections=json.loads(Path('scene.json').read_text()).get('render',{}).get('triplanar',{})
    if projections:
        if any(int(i)>=len(m) or 'rmTile' in m[int(i)] for i in projections):
            raise ValueError('Projection requires a valid material without tangent maps')
        defs.extend(['#define TRI_SCALE','const float spatialScale[%d]=float[]('%len(m)+','.join(val(projections.get(str(i),0)) for i in range(len(m)))+');'])
    if any('surfaceDetail' in r for r in m):
        from compiler.materials.detail import surface_detail
        if any('surfaceDetail' in r and 'rmTile' in r for r in m):
            raise ValueError('Surface detail and tangent maps are mutually exclusive')
        defs.extend(['#define MICRO_SURFACE',table('micro',[surface_detail(r.get('surfaceDetail',[0]*4)) for r in m])])
    rough=sorted({(q['band'],q['rough']) for q in m if not q['emit'] and 'rmTile' not in q})
    if not rough:rough=[(0,.5)]
    terms=['r<'+val((a[1]+b[1])*.5)+'?'+val(a[0])+':' for a,b in zip(rough,rough[1:]) if a[0]!=b[0]]
    defs.append('float roughBand(float r){return '+''.join(terms)+val(rough[-1][0])+';}')
    defs.append(table('emissionTint',[r.get('emission',[1]*3) for r in m]))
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
    # missing column with that row's closest available probe.
    xs,ys=[sorted({q['p'][j] for q in p}) for j in (0,1)]
    # Free positions use the weighted volume lookup. Keep the unused regular
    # grid variant well-formed without assuming an ordering of custom positions.
    if 'customCount' in f:xs,ys=[p[0]['p'][0]],[p[0]['p'][1]]
    cells=[]
    for y in ys:
        row=[i for i,q in enumerate(p) if q['p'][1]==y]
        cells.extend(min(row,key=lambda i:abs(p[i]['p'][0]-x)) for x in xs)
    def pitch(axis):
        if len(axis)==1:return 1.
        d=axis[1]-axis[0]
        assert all(abs(a-b-d)<1e-5 for a,b in zip(axis[1:],axis))
        return d
    # Bound the start of the ordered probe range using the same attenuation
    # as the fragment shader. Drop rows only after their weight vanishes.
    budget=min(quality['probes'],len(p))
    limits=[]
    for i,q in enumerate(p[:-budget]):
        a=q['p'][1];edge=q['hi'][1]
        t=max(0,(41*(1.e-5**-.5-.65)-40*(a-edge)**2))**.5
        limits.append((a+40*edge+t)/41)
    defs.append('int firstActive(float y){return '+''.join('y<'+val(v)+'?'+str(i)+':' for i,v in enumerate(limits))+str(len(limits))+';}')
    defs.extend(['#define PROBES '+str(quality['probes'] if quality['probes']<=4 else budget),
                 '#define STEPS '+str(quality['steps']),
                 'const ivec2 lattice=ivec2(%d,%d);'%(len(xs),len(ys)),
                 'const vec2 firstProbe='+val([xs[0],ys[0]])+';',
                 'const vec2 pitch='+val([pitch(xs),pitch(ys)])+';',
                 'const int probeID[%d]=int[]('%len(cells)+','.join(map(str,cells))+');'])
    code=options((SHADERS/'surface.frag').read_text()).replace('// SURFACE_DETAIL',(SHADERS/'detail.glsl').read_text())
    code=code.replace('// VISOR',(SHADERS/'scan.glsl').read_text()+(SHADERS/'live.glsl').read_text())
    code=code.replace('// FINISH_MAP',(SHADERS/'finish.glsl').read_text())
    functions=stage=''
    if any('principled' in q for q in m):
        surface=[q.get('principled',{}) for q in m]
        defs.append(table('pigment',[q.get('color',[0]*3)+[q.get('metal',-1)] for q in surface]))
        defs.append(table('optics',[[q.get(k,0) for k in ('ior','transmission','anisotropy','rotation')] for q in surface]))
        defs.append(table('finish',[[q.get(k,0) for k in ('coat','coatRough','coatIOR')]+[0] for q in surface]))
        defs.append(table('medium',[q.get('radius',[0]*3)+[q.get('subsurface',0)] for q in surface]))
        defs.append(table('attenuation',[q.get('absorption',[0]*3)+[q.get('thickness',0)] for q in surface]))
        functions=(SHADERS/'surface.glsl').read_text()+(SHADERS/'mesh_surface.glsl').read_text()
        stage='''  float curvature=sqrt((dot(dFdx(n),dFdx(n))+dot(dFdy(n),dFdy(n)))/
                       max(1.e-12,dot(dx,dx)+dot(dy,dy)));
  if(pigment[k].w>=0.){
    if(inspect(pigment[k].rgb*base,n,s.x,irradiance))return;
    pixel=vec4(displayColor(meshSurface(base,n,v,irradiance,dx,dy,du,dv,curvature,s.x,band)),1.);
    return;
  }
'''
    return (code.replace('// SCENE_DATA','\n'.join(defs))
            .replace('// MATERIAL_FUNCTIONS\n',functions)
            .replace('// MATERIAL_PASS\n',stage))

def local_shader():
    rows=json.loads(Path('out/local.json').read_text())
    def vec(v):
        return 'vec%d('%len(v)+','.join(str(float(x)) for x in v)+')'
    def array(key,values):
        return f'const vec{len(values[0])} {key}[{len(rows)}]=vec{len(values[0])}[]('+','.join(map(vec,values))+');'
    q=[r.get('principled',{}) for r in rows]
    offset=json.loads(Path('out/page.json').read_text())['offset']
    defs=['const float thicknessOffset='+str(float(offset))+';',array('paint',[r.get('color',[1,1,1])+[r.get('metal',0)] for r in q]),
          array('finish',[[a.get('rough',r.get('rough')),a.get('ior',1.5),a.get('coat',0),a.get('coatRough',.1)] for a,r in zip(q,rows)]),
          array('volume',[a.get('absorption',[0,0,0])+[a.get('transmission',0)] for a in q]),
          array('textureInfo',[[r.get(k,-1) for k in ('tile','gain','offset','F0')] for r in rows]),
          array('axis',[[a.get('anisotropy',0),a.get('rotation',0)] for a in q])]
    header=options((SHADERS/'surface.frag').read_text()).split('uniform highp sampler2D environmentMap')[0]
    return '\n'.join([header.replace('\n','\n#define LOCAL_PAGE\n',1),'const float PI=3.14159265359;',*defs,(SHADERS/'surface.glsl').read_text(),(SHADERS/'local.frag').read_text().replace('// VISOR',(SHADERS/'scan.glsl').read_text())])
