"""Round-trip an exported mesh edit through Blender, including a cache safety check."""
from pathlib import Path
import json,sys,shutil,tempfile,subprocess
import numpy as np

root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as work:
    wd=Path(work)
    for name in ['scene.json','unit.blend']:shutil.copy(root/'examples/fixture'/name,wd/name)
    def build(name,*args):
        dest=wd/name
        subprocess.run([sys.executable,str(root/'compile.py'),str(wd/'scene.json'),str(dest),'--size','256','--spp','3',*args],check=True)
        return json.JSONDecoder().raw_decode(dest.read_text().split('const assets=',1)[1])[0]
    a=build('original.html')
    original={p.name:p.read_bytes() for p in (wd/'transport').iterdir()}
    i=min(range(len(a['draws'])),key=lambda j:a['draws'][j][5])
    obj=a['catalog'][i]
    pivot=a['draws'][i][2:5]
    lights=[dict(q,gain=1,source=j) for j,q in enumerate(a['lighting']['area'])]
    probes=[dict(q,radius=4,source=j) for j,q in enumerate(a['lighting']['probes'])]
    edit=dict(name=obj['label'],pivot=pivot,p=(np.array(pivot)+[.2,0,.12]).tolist(),scale=[1.15,.8,.9],rotation=[0,0,90])
    rig=dict(version=2,scene=a['title'],lights=lights,probes=probes,objects=[edit])
    (wd/'rig.json').write_text(json.dumps(rig))
    b=build('edited.html','--rig',str(wd/'rig.json'))
    j=next(k for k,o in enumerate(b['catalog']) if o['label']==obj['label'])
    np.testing.assert_allclose(edit['p'],b['draws'][j][2:5],atol=.0001)
    np.testing.assert_allclose(np.array(obj['extent'])[[1,0,2]]*[.8,1.15,.9],b['catalog'][j]['extent'],atol=.0001)
    assert a['map']!=b['map'] and a['mesh']!=b['mesh']
    assert len(b['lighting']['area'])==len(lights)
    assert original=={p.name:p.read_bytes() for p in (wd/'transport').iterdir()}
    assert (wd/'unit.blend').read_bytes()==(root/'examples/fixture/unit.blend').read_bytes()
    print('PASS: XYZ, nonuniform scale, rotation, new map, unchanged cache and source')

    def selective():
        (wd/'rig.json').write_text(json.dumps(rig))
        return build('partial.html','--rig',str(wd/'rig.json'),'--selective')
    c=selective()
    assert c['mesh']==b['mesh'] and c['map']!=a['map']
    rig['objects']=[dict(edit,hidden=True)]
    hidden=selective()
    assert len(hidden['catalog'])==len(a['catalog'])-1
    assert all(o['label']!=obj['label'] for o in hidden['catalog'])
    rig['objects']=[]
    import math,base64,io
    from PIL import Image
    def field(x):
        return np.asarray(Image.open(io.BytesIO(base64.b64decode(x['field'].split(',')[1]))))
    q=probes[0]
    q['radius']=max(1.,.68*math.dist(q['lo'],q['hi']))
    c=selective()
    assert all(a[k]==c[k] for k in ['map','sun','field','distance'])
    q['radius']*=1.2
    c=selective()
    assert np.array_equal(field(c),field(a)) and c['lighting']['probes'][0]['radius']==q['radius']
    probes.append(dict(q,p=[q['p'][0]+.14,*q['p'][1:]],source=-1))
    c=selective()
    first,second=np.split(field(c),2)
    assert np.array_equal(first,field(a)) and not np.array_equal(first,second)
    probes.clear()
    assert selective()['lighting']['customCount']==0
    probes.append(q)
    lights[0]['gain']=.45
    c=selective()
    assert a['map']!=c['map'] and a['direct']!=c['direct']
    assert all(a[k]==c[k] for k in ['mesh','sun','distance'])
    assert original=={p.name:p.read_bytes() for p in (wd/'transport').iterdir()}
    print('PASS: selective geometry, unchanged, influence, capture insertion/removal and area light')
