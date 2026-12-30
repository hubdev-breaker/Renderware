"""Exercise the public asset contract without a renderer or DCC process."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from assets.geometry import read_geometry
from assets.store import Store, atomic, encode
from assets.scene import export_scene, load_scene, manifest, write_scene
from distribution.web_package import package


def reject(action, *args):
    try:
        action(*args)
    except (ValueError, FileNotFoundError):
        return
    raise AssertionError('Accepted invalid input to ' + action.__name__)


def test(folder):
    store = Store(folder)
    paths = [folder/(n + '.rw') for n in ('Casa','Aurea')]
    left, right = map(manifest, paths)
    one, two = store.closure(left), store.closure(right)
    overlap = one.keys() & two.keys()
    assert all(any(k.startswith(prefix+':') for k in overlap) for prefix in ('rgba8','recipe'))
    for root in (left, right):
        layout = store.read(root['placement'], 'placement')
        for obj in layout['objects']:
            ids = store.closure(obj['geometry'])
            assert {r.split(':')[0] for r in ids} == {'geometry','vertices','indices'}
        for rows in layout['surface']['tables'].values():
            for item in rows:
                ref = item['material']
                material = store.read(ref, 'material')
                assert 'band' not in material
                if 'principled' in material and 'tile' not in material['principled']:
                    assert not any(r.startswith(('jpeg:', 'png:')) for r in store.closure(ref))
    result = dict(per_scene=[len(one),len(two)], shared=len(overlap), unique=len(one|two),
                  stored_bytes=sum((one|two).values()), shared_bytes=sum(one[k] for k in overlap))
    print(json.dumps(result))
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        dest = work/'reused.rw'
        export_scene(paths[0], dest)
        local = Store(work)
        assert local.closure(manifest(dest)) == one
        before = {k:local.path(k).stat().st_mtime_ns for k in one}
        snapshot = load_scene(dest)
        assert 'materials' not in snapshot['lighting'] and 'borders' not in snapshot
        # A different application and camera set use the same resource objects.
        snapshot['views'] = snapshot['views'][1:3]
        snapshot['title'] = 'Editorial'
        copy = work/'other.rw'
        reject(write_scene, copy, snapshot, local)
        reject(export_scene, dest, dest)
        export_scene(dest, copy, title=snapshot['title'], views=snapshot['views'])
        assert manifest(copy)['lighting'] == left['lighting']
        assert load_scene(copy) == snapshot
        assert all(local.path(k).stat().st_mtime_ns == stamp for k,stamp in before.items())
        assert len(list(local.root.glob('*/*'))) == len(one)
        reject(local.read, '../etc', 'geometry')
        reject(local.read, left['lighting'], 'material')
        reject(local.read, 'png:'+'x'*64, 'png')
        reject(local.read, 'material:'+'f'*64, 'material')
        # Damage and restoration are confined to a private copy.
        row = local.read(left['placement'], 'placement')['objects'][0]
        geo = row['geometry']
        chunk = local.path(local.read(geo, 'geometry')['vertices'])
        original = chunk.read_bytes()
        chunk.write_bytes(bytes([original[0]^255]) + original[1:])
        reject(read_geometry, local, geo)
        reject(store.closure, geo, local)
        assert manifest(dest) == left
        html = work/'web'/('reused.html')
        atomic(html,b'previous')
        reject(package,dest,html.parent)
        assert html.read_bytes() == b'previous'
        chunk.write_bytes(original)
        assert load_scene(dest)['title'] == left['title']
        # Geometry and material can be copied without UVs, shaders, lighting or the scene.
        minimal = Store(work/'selected')
        for ref in (geo,layout['surface']['tables']['main'][14]['material']):
            store.closure(ref, minimal)
        read_geometry(minimal,geo)
        assert not any(p.suffix in ('.uv','.lighting','.programs') for p in minimal.root.glob('*/*'))
        # Both roots are present. A foreign light field or a stale shader must fail on
        # compatibility, independently of missing files or checksum failures.
        for field in ('placement','lighting','programs'):
            bad = work/'wrong.rw'
            atomic(bad,encode(dict(left,**{field:right[field]})))
            store.closure(right[field], local)
            reject(load_scene,bad)
        for value in (True,0,999):
            atomic(bad,encode(dict(left,version=value)))
            reject(load_scene,bad)
        package(dest,html.parent)
        first = html.read_bytes()
        part = next((html.parent/'parts').glob('*.js'))
        part.write_bytes(b'broken')
        reject(package,dest,html.parent)
        assert html.read_bytes()==first
    print('PASS: resource closure, copy, immutable reuse, stale lighting, validation and failed publication')


if __name__=='__main__':
    test(Path(sys.argv[1] if len(sys.argv)>1 else 'build/scenes'))
