"""Render temporary constant Principled assignments without altering the scene files."""
from pathlib import Path
import json,sys,os
from shader import compile_shader
values=json.loads(Path('out/lighting.json').read_text())['materials']
folder=Path('out') if Path('out/surfaces.json').exists() else Path('studio')
samples=json.loads((folder/'surfaces.json').read_text())
for i,m in enumerate(values):
    if m['emit'] or 'rmTile' in m:continue
    q=samples[i%len(samples)]
    m.update(principled=dict(q,thickness=.1),rough=q['rough'],height=0.)
def test_shader(*args,**kwargs):return compile_shader(*args,**kwargs,materials=values)
src=Path('verify.py').read_text().split('import json,sys')[0]
exec(src.replace('compile_shader(profile,','test_shader(profile,').replace('W,H=1080,720','W,H=480,320'))
for key,pose in json.load(open('views.json')).items():
    a=view('motion',*pose)
    assert np.isfinite(a).all() and a.std()>3
print('Principled mesh path passed',profile,'adaptive',adaptive)
