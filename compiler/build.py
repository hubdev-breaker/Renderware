"""Assemble the compiled render data. Run in the pipeline workspace."""
from pathlib import Path
from PIL import Image
import json,sys
from assets.scene import write_scene
from assets.store import Store
from compiler.materials.layers import prepare, adjust_pigment
from compiler.geometry.compact_mesh import pack
from compiler.lighting.radiance_atlas import bake
from compiler.lighting.adaptive import bake_visibility
from compiler.shader import SHADERS,compile_shader,profile_settings,local_shader
from compiler.lighting.reconstruct import diffuse_levels
from compiler.geometry.catalog import describe
from compiler.materials.finishes import assign_recipes,surfaces
from compiler.lighting.seam_patches import seam_patches
from compiler.geometry.voxel import per_draw
from compiler.lighting.receivers import samples


def main():
    out=Path('out')
    spec=json.loads(Path('scene.json').read_text())
    views=spec['views']
    def data(name):
        return (out/name).read_bytes()
    def image(name,kind='png'):
        return kind,data(name)
    side,files=prepare()
    Image.open(out/'view.png').convert('RGB').save(out/'view.png')
    buffers=pack()
    volume=json.loads((out/'volume.json').read_text())
    lighting=json.loads((out/'lighting.json').read_text())
    n,half=diffuse_levels(out,lighting)
    profiles=profile_settings(n,half)
    bake_visibility(out)
    radiance=bake(out)
    local=any(d[6]=='local' for d in buffers['draws'])
    assets=dict(draws=buffers['draws'],indexSize=buffers['indexSize'],pack=volume['pack'],grid=volume['dim'],
        render=spec.get('render',{}),title=spec['title'],navigation=spec.get('navigation',{}),views=views,
        vs=(SHADERS/'geometry.vert').read_text(),profiles=profiles,mesh=data('vertices.bin'),index=data('elements.bin'),
        tiles=[image(*item) for item in files],side=side,localFS=local_shader() if local else None,
        localMap=image('local.png') if local else None,
        radianceMiB=[round(radiance[key]/2**20,2) for key in ('direct_bytes','atlas_bytes')])
    for key,name in dict(lut='view',distance='distance',field='field',sun='sun',sunSmall='sun-small',
        compactSun='visibility',compactSmall='visibility-small',mapSmall='light-small',map='filtered',
        direct='direct-view',indirect='indirect-view',radiance='radiance').items():assets[key]=image(name+'.png')
    # A non-solar rig has no directional visibility term.
    if not any(lighting['sun']['energy']):
        Image.new('L',(1,1),255).save(out/'constant.png')
        for key in ('sun','sunSmall','compactSun','compactSmall'):assets[key]=image('constant.png')
    assets["occluders"]=per_draw(out,buffers,volume)
    materials=lighting.pop('materials')
    adjust_pigment(out,materials,assets["render"].get("pigmentContrast",{}))
    assign_recipes(materials,spec.get('render',{}).get('finishes',{}))
    mesh_info=describe(assets,json.loads((out/'labels.json').read_text()))
    assets.update(catalog=mesh_info['catalog'],lighting=lighting,
                  materials=dict(main=materials,local=json.loads((out/'local.json').read_text()) if local else []))
    assets["occluders"]["surfaces"]=samples(out,assets)
    assets['surfaceData']=surfaces()
    assets['patches']=seam_patches(assets,mesh_info['borders'])
    for key,dense,adaptive in [('fs',True,False),('compactFS',False,False),('adaptiveFS',True,True),('combinedFS',False,True)]:
        assets[key]={k:compile_shader(profiles[k],lighting,materials,dense=dense,adaptive=adaptive) for k in profiles}

    write_scene(out/'scene.rw',assets,Store(sys.argv[1]))


if __name__=="__main__":
    main()
