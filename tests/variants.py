"""Check rigid reuse, all ten local variants, mismatches and publication."""
from pathlib import Path
from tempfile import TemporaryDirectory
import copy
import json
import os
import subprocess
import sys
import time

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from assets.scene import export_scene, load_scene, manifest
from assets.store import Store, atomic, encode
from distribution.web_package import package
from tools.variants.__main__ import prepare


def reject(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError('Unsafe lighting accepted')


def run(work, folder):
    inputs = Path('build/scenes')
    source = Store(inputs)
    dest = Store(folder)
    folder.mkdir(exist_ok=True, parents=True)
    work.mkdir(exist_ok=True, parents=True)
    frame = dict(origin=[29.5,-71.25,3], yaw=62)
    output = {}
    for name in ('Casa','Aurea'):
        original = inputs/(name+'.rw')
        base = manifest(original)
        refs = source.closure(base)
        data = load_scene(original)
        prefix = folder/(name+'-rigid.rw')
        export_scene(original, prefix, frame=frame)
        assert dest.closure(manifest(prefix)) == refs
        assert load_scene(prefix) == dict(data, frame=frame)
        target = folder/'untouched.rw'
        atomic(target,b'preserved')
        for invalid in [dict(frame, yaw=True), dict(frame, scale=2), dict(frame, origin=[1,2,float('nan')])]:
            reject(export_scene, prefix, target, frame=invalid)
        output[name] = {}
        for key in ['off','color','light','move','remove']:
            stem = name+'-'+key
            rig = json.loads((work/(stem+'.json')).read_bytes())
            variant = folder/(stem+'.rw')
            start = time.monotonic()
            export_scene(prefix, variant, rig=rig, prepare=prepare)
            elapsed = time.monotonic()-start
            item = manifest(variant)
            assert item['lighting'] == base['lighting'] and item['placement'] == base['placement']
            delta = {k:n for k,n in dest.closure(item).items() if k not in refs}
            assert {k.split(':')[0] for k in delta} <= {'variant','correction','cells','delta'}
            linked = load_scene(variant)
            extra = {k:linked.pop(k) for k in ('variant','frame','correction')}
            assert linked == data
            del linked
            atomic(work/(stem+'.linked'),encode(extra))
            output[name][key] = dict(extraBytes=sum(delta.values()), prepareSeconds=round(elapsed,3))
            if key == 'move':
                # A saved patch is local. Reframing must reuse the exact same correction.
                second = folder/(name+'-again.rw')
                export_scene(variant, second, frame=dict(frame,yaw=-95), title='Test')
                assert manifest(second)['correction'] == item['correction']
                assert load_scene(second)['variant']['scene'] == 'Test'
                other = manifest(folder/(name+'-off.rw'))
                wrong = folder/(name+'-wrong.rw')
                atomic(wrong, encode(dict(item,correction=other['correction'])))
                reject(load_scene, wrong)
                foreign = manifest(inputs/('Casa.rw' if name=='Aurea' else 'Aurea.rw'))
                source.closure(foreign,dest)
                atomic(wrong,encode(dict(foreign,variant=item['variant'])))
                reject(load_scene, wrong)
                atomic(wrong,encode(dict(base,correction=item['correction'])))
                reject(load_scene, wrong)
                record = dest.read(item['correction'], 'correction')
                for bad in [dict(record,version=2),dict(record,lo=[-2,0,0]),
                            dict(record,atlas=dest.put('delta',b'bad'))]:
                    atomic(wrong,encode(dict(item,correction=dest.put('correction',bad))))
                    reject(load_scene,wrong)
                wrong.unlink()
                for bad in [dict(name='unknown'),dict(pivot=[42,42,42]),dict(p=[99,99,99])]:
                    badrig = copy.deepcopy(rig)
                    badrig['objects'][0].update(bad)
                    reject(export_scene,prefix,target,rig=badrig)
                dup = copy.deepcopy(rig)
                dup['lights'][1]['source'] = dup['lights'][0]['source']
                reject(export_scene,prefix,target,rig=dup)
                assert target.read_bytes() == b'preserved'
                package(variant,work/'examples')
        del data
    (work/'storage.json').write_bytes(encode(output))
    subprocess.run(['node','tests/instances.cjs',str(work)],check=True)
    subprocess.run(['node','tests/bundle.cjs'],check=True,env=dict(os.environ,VARIANT=str(work/'examples')))
    print('PASS: rigid reuse, ten selective corrections, stale input rejection and packaged launch')


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        if len(sys.argv)>1:
            work = Path(sys.argv[1])
        else:
            work = folder/'jobs'
            work.mkdir()
            for n in ['Casa','Aurea']:
                data = load_scene('build/scenes/'+n+'.rw')
                atomic(work/(n+'.json'),encode({k:data[k] for k in ('title','catalog','draws','occluders','lighting')}))
            subprocess.run(['node','tests/edits.cjs',str(work)],check=True)
        run(work, folder/'out')
