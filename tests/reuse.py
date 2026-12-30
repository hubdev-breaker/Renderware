"""Use only exported resources to author a third Blender project, rebake and draw it."""
from pathlib import Path
import json
import os
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from assets.scene import load_scene, manifest
from assets.store import Store


def author(args):
    import bpy
    from compiler.blender.library import material, mesh, apply_finish
    wd = Path(args[0])
    store = Store(wd)
    geometry, fabric, pbr, stone, recipe = args[1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new('World')
    scene.world.use_nodes = True
    # Reuse a constant Principled surface and its detail, then replace just the finish.
    cloth = material(store, fabric, 'Fabric')
    assert cloth['rw_finish'] == 'woven'
    apply_finish(store, recipe, cloth)
    assert cloth['rw_finish'] == 'mineral'
    mapped = material(store, pbr, 'Paint')
    glossy = material(store, stone, 'Stone')
    assert sum(bool(im.packed_file) for im in bpy.data.images) >= 4
    for i, mat in enumerate([cloth, mapped, glossy]):
        ob = mesh(store, geometry, 'Panel '+str(i), [mat])
        scene.collection.objects.link(ob)
        assert 'Detail' in ob.data.uv_layers and 'Atlas' not in ob.data.uv_layers
        ob.location = (1.393+(i-1)*2.1, -11.6, .15)
    bpy.ops.object.light_add(type='SUN', rotation=(.17,.24,.52))
    bpy.context.object.data.energy = 2
    bpy.ops.wm.save_as_mainfile(filepath=str(wd/'reused.blend'))


def test(folder):
    from PIL import Image
    import numpy as np
    store = Store(folder)
    def read(name):
        return store.read(manifest(folder/(name+'.rw'))['placement'], 'placement')
    a, b = read('Casa'), read('Aurea')
    geo = next(o['geometry'] for o in a['objects'] if o['info']['label']=='Tapete')
    def pick(source, i):
        return source['surface']['tables']['main'][i]['material']
    ids = [geo, pick(b,14), pick(a,10), pick(b,0), a['surface']['recipes']['mineral']]
    with TemporaryDirectory() as tmp:
        wd = Path(tmp)
        for ref in ids:
            store.closure(ref, Store(wd))
        assert not list(wd.rglob('*.lighting')) and not list(wd.rglob('*.uv'))
        def call(*args, **kw):
            subprocess.run(args, cwd=wd, env=dict(os.environ,PWD=str(wd),**kw), check=True)
        call('blender','-b','-t','2','--python-exit-code','1','-P',str(Path(__file__).resolve()),'--', str(wd), *ids)
        spec=dict(source='reused.blend',title='Reused',views=[dict(label='View',pose=[0,-4,3,0,-.62])],
                  transport=dict(grid=[1,1]),render=dict(detail=1))
        (wd/'scene.json').write_text(json.dumps(spec))
        call(sys.executable,ROOT/'compile.py','scene.json','new.rw','--size','256','--spp','3')
        data = load_scene(wd/'new.rw')
        assert len(data['draws']) == 3
        assert all(row[1] == 3*store.read(geo,'geometry')['triangles'] for row in data['draws'])
        rows = data['materials']['main']
        assert any('rmTile' in m and 'normalTile' in m for m in rows)
        assert any(m.get('recipe')=='mineral' and 'surfaceDetail' in m for m in rows)
        assert any('tile' in m.get('principled', {}) for m in rows)
        assert manifest(wd/'new.rw')['lighting'] not in {manifest(folder/(n+'.rw'))['lighting'] for n in ('Casa','Aurea')}
        call(sys.executable, '-m', 'distribution.bundle', 'new.rw','new.html','--no-inspector', PYTHONPATH=str(ROOT))
        call(sys.executable, ROOT/'tests/render.py','new.html','sample','0',SIZE='384x256',PROFILE='medium')
        frame = np.asarray(Image.open(wd/'sample0.png'))
        assert frame.std()>4
        print('PASS: isolated geometry, assigned PBR and recipe, third Blender scene, new bake, independent GLES draw')


if __name__ == '__main__':
    if '--' in sys.argv:
        author(sys.argv[sys.argv.index('--')+1:])
    else:
        test(Path(sys.argv[1] if len(sys.argv)>1 else 'build/scenes').resolve())
