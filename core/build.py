from pathlib import Path
from PIL import Image
import base64,json,numpy as np
from layers import prepare
from compact_mesh import pack
from radiance_atlas import bake
from adaptive import bake_visibility
from shader import compile_shader,profiles,local_shader

out=Path('out')
spec=json.loads(Path('scene.json').read_text())
views=spec['views']
def data(name):
    return base64.b64encode((out/name).read_bytes()).decode()
def image(name,kind='png'):
    return f'data:image/{kind};base64,'+data(name)
side,files=prepare()
Image.open(out/'view.png').convert('RGB').save(out/'view.png')
buffers=pack()
volume=json.loads((out/'volume.json').read_text())
from reconstruct import prepare_light
lighting=json.loads((out/'lighting.json').read_text())
src=prepare_light(out,lighting)
n=len(src)
if src.shape!=(n,n,3) or n%2 or n>4096:raise ValueError('Invalid transport size')
half=n//2
divider=25.5
linear=np.exp2(np.arange(256,dtype='f')/divider)
dst=np.zeros((half,half,3),'u1')
for i in range(3):
    samples=linear[src[:,:,i]].reshape(half,2,half,2)
    dst[:,:,i]=np.rint(np.log2(samples.mean((1,3)))*divider).astype('u1')
Image.fromarray(dst).save(out/'light-small.png')
Image.open(out/'sun.png').resize((half,half),Image.Resampling.BOX).save(out/'sun-small.png')
for profile in profiles.values():profile['atlas']=n if not profile['small'] else half
bake_visibility(out)
radiance=bake(out)
local=any(d[6]=='local' for d in buffers['draws'])
assets=dict(draws=buffers['draws'],indexSize=buffers['indexSize'],pack=volume['pack'],grid=volume['dim'],
    render=spec.get('render',{}),title=spec['title'],navigation=spec.get('navigation',{}),views=views,
    refs={str(i):image(f'ref{i}.png') for i,v in enumerate(views) if 'reference' in v},
    vs=Path('geometry.vert').read_text(),profiles=profiles,mesh=data('vertices.bin'),index=data('elements.bin'),
    tiles=[image(*item) for item in files],side=side,localFS=local_shader() if local else None,
    localMap=image('local.png') if local else None,studio=data('lab.html') if (out/'lab.html').exists() else None,
    radianceMiB=[round(radiance[key]/2**20,2) for key in ('direct_bytes','atlas_bytes')])
for key,name in dict(lut='view',distance='distance',field='field',sun='sun',sunSmall='sun-small',
    compactSun='visibility',compactSmall='visibility-small',mapSmall='light-small',map='filtered',
    direct='direct-view',indirect='indirect-view',radiance='radiance').items():assets[key]=image(name+'.png')
# A non-solar rig has no directional visibility term, including in the visor.
if not any(lighting['sun']['energy']):
    Image.new('L',(1,1),255).save(out/'constant.png')
    for key in ('sun','sunSmall','compactSun','compactSmall'):assets[key]=image('constant.png')
from inspection import player,describe,surfaces,seam_patches
from voxel import per_draw
assets["occluders"]=per_draw(out,buffers,volume)
assets.update(describe(assets,lighting,json.loads((out/'local.json').read_text()) if local else [],
    json.loads((out/'labels.json').read_text()),spec.get('render',{}).get('finishes',{})))
from receivers import samples
assets["occluders"]["surfaces"]=samples(out,assets)
surfaces(assets)
seam_patches(assets)
for key,dense,adaptive in [('fs',True,False),('compactFS',False,False),('adaptiveFS',True,True),('combinedFS',False,True)]:
    assets[key]={k:compile_shader(k,lighting,dense=dense,adaptive=adaptive) for k in profiles}

html=player()
payload=json.dumps(assets,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')
(out/'player.html').write_text(html.replace('__ASSETS__',payload))
