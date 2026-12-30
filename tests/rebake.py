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
