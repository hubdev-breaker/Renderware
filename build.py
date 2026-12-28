from pathlib import Path
import base64,json,hashlib,sys
from PIL import Image
import numpy as np
from shader import compile_shader,profiles,texture_files,local_shader
out=Path('out')
def data(f,prefix=''):
    return prefix+base64.b64encode((out/f).read_bytes()).decode('ascii')
# The two-pixel edge extension guarantees a 2x2 footprint stays inside each
# chart's gutter. Average irradiance in linear space before log compression.
def light_profile():
    src=np.asarray(Image.open(out/'light.png'))
    assert src.shape==(4096,4096,3)
    linear=np.exp2(np.arange(256,dtype='f')/51.)
    dst=np.zeros((2048,2048,3),'u1')
    for i in range(3):
        samples=linear[src[:,:,i]].reshape(2048,2,2048,2)
        dst[:,:,i]=np.rint(np.log2(samples.mean((1,3)))*51).astype('u1')
    Image.fromarray(dst).save(out/'light-2k.png')
    Image.open(out/'sun.png').resize((2048,2048),Image.Resampling.BOX).save(out/'sun-2k.png')
if '--assemble' in sys.argv:
    radiance=json.loads((out/'radiance.json').read_text())
else:
    light_profile()
    from adaptive import bake_visibility
    bake_visibility(out)
    from radiance_atlas import bake
    radiance=bake(out)
shots=json.loads(Path('views.json').read_text())
# The optional comparison overlay is never sampled by the scene shaders.
# Do not present a previous export's cameras as a control for the new geometry.
cutoff=max((out/'mesh').stat().st_mtime,Path('views.json').stat().st_mtime)
# Reuse the certified captures for unchanged rooms of the distributed mesh.
pin=json.loads(Path('references.json').read_text())
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
pinned=pin['mesh']==digest(out/'mesh') and pin['views']==digest(Path('views.json'))
refs={}
for name in ('hall','room','chair','handle','threshold','window','bedroom','bed','objects','glass'):
    path=out/(name+'-cycles.png')
    if path.exists() and (path.stat().st_mtime>=cutoff or (pinned and pin['images'].get(name)==digest(path))):
        refs[name]=data(path.name,'data:image/png;base64,')
from compact_mesh import pack
buffers=pack()
assets=dict(draws=buffers['draws'],indexSize=buffers['indexSize'],pack=json.loads((out/'volume.json').read_text())['pack'],poses=shots,refs=refs,lut=data('view.png','data:image/png;base64,'),vs=Path('room.vert').read_text(),profiles=profiles,fs={k:compile_shader(k,dense=True) for k in profiles},compactFS={k:compile_shader(k) for k in profiles},distance=data('distance.png','data:image/png;base64,'),field=data('field.png','data:image/png;base64,'),sun=data('sun.png','data:image/png;base64,'),sunSmall=data('sun-2k.png','data:image/png;base64,'),compactSun=data('visibility.png','data:image/png;base64,'),compactSmall=data('visibility-2k.png','data:image/png;base64,'),mapSmall=data('light-2k.png','data:image/png;base64,'),grid=json.loads((out/'volume.json').read_text())['dim'],mesh=data('vertices.bin'),index=data('elements.bin'),map=data('light.png','data:image/png;base64,'),localFS=local_shader(),tiles=[data(f,'data:image/'+('jpeg' if f.endswith('.jpg') else 'png')+';base64,') for f in texture_files()])
from studio_build import build as build_studio
assets.update(localMap=data('local.png','data:image/png;base64,'),studio=build_studio(out),
              direct=data('direct.png','data:image/png;base64,'),
              indirect=data('indirect.png','data:image/png;base64,'),
              radiance=data('radiance.png','data:image/png;base64,'),
              radianceMiB=[round(radiance[key]/2**20,2) for key in ('direct_bytes','atlas_bytes')],
              adaptiveFS={k:compile_shader(k,dense=True,adaptive=True) for k in profiles},
              combinedFS={k:compile_shader(k,adaptive=True) for k in profiles})
for name,code in assets['fs'].items():(out/(name+'.frag')).write_text(code)
for name,code in assets['compactFS'].items():(out/(name+'-compact.frag')).write_text(code)
html=Path('player.html').read_text()
for name,code in [('MOTION',Path('motion.js').read_text()),('RUNTIME',Path('runtime.js').read_text()),('ASSETS',json.dumps(assets))]:
    html=html.replace('__'+name+'__',code)
(out/'Casa.html').write_text(html)

# Source checkout variant. Classic script resources work on file:// without a server.
# Keep the same raw payload as Casa.html, split at asset boundaries for hosting.
folder=out/'player'
folder.mkdir(exist_ok=True)
loader=''
external={}
for key in ['mesh','map','index','refs','radiance','field','studio','direct','indirect','localMap']:
    s=assets.pop(key)
    if key=='refs':
        extra={k:s.pop(k) for k in ('objects','glass') if k in s}
        (folder/'close.js').write_text('const closeData='+json.dumps(extra)+';')
        loader+='<script src="close.js"></script>'
    if key=='mesh':
        # Small enough for hosts with a 12 MiB file limit.
        half=len(s)//2
        (folder/'mesh-a.js').write_text('const meshA='+json.dumps(s[:half])+';')
        loader+='<script src="mesh-a.js"></script>'
        (folder/'mesh.js').write_text('const meshData=meshA+'+json.dumps(s[half:])+';')
    else:
        (folder/(key+'.js')).write_text('const '+key+'Data='+json.dumps(s)+';')
    loader+='<script src="'+key+'.js"></script>'
    external[key]=s
small=Path('player.html').read_text()
small=small.replace('<script>',loader+'<script>').replace('__ASSETS__','Object.assign('+json.dumps(assets)+',{mesh:meshData,map:mapData,index:indexData,refs:Object.assign(refsData,closeData),radiance:radianceData,field:fieldData,studio:studioData,direct:directData,indirect:indirectData,localMap:localMapData})')
for key,file in [('MOTION','motion.js'),('RUNTIME','runtime.js')]:
    small=small.replace('__'+key+'__',Path(file).read_text())
(folder/'index.html').write_text(small)
