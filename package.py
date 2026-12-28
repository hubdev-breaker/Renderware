"""Build a compact player download and the offline archive with source and tests."""
from pathlib import Path
import zipfile, subprocess as sp, hashlib,sys
out=Path('out')
def verify(path):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None and z.read('Casa.html')==(out/'Casa.html').read_bytes()
    print(path.name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest())
player=out/'Casa_3.12.zip'
with zipfile.ZipFile(player,'w',zipfile.ZIP_DEFLATED,6) as z:
    z.write(out/'Casa.html','Casa.html')
verify(player)
if '--player' in sys.argv:sys.exit()
kit=out/'Adaptive_Radiance_3.12.zip'
with zipfile.ZipFile(kit,'w',zipfile.ZIP_DEFLATED,6) as z:
    for name in ['RADIANCE.md','radiance_atlas.py','radiance_demo.py','test_atlas.py']:
        z.write(name,name)
with zipfile.ZipFile(kit) as z:assert z.testzip() is None
file=out/'Renderware_3.12.zip'
with zipfile.ZipFile(file,'w',zipfile.ZIP_DEFLATED,6) as z:
    for name in ['Casa.html','Materiais.html','comparison.json','geometry.json','framing.json','stability-maximum.json','stability-medium.json','stability-light.json','noise.json']:
        z.write(out/name,name)
    z.write(out/'Casa.blend' if (out/'Casa.blend').exists() else 'assets/Casa.blend','assets/Casa.blend')
    for name in ['direct.png','indirect.png','light.png','field.png','sun.png','distance.png','volume.json','lighting.json']:
        z.write(out/name,'assets/'+name)
    for path in sorted(out.glob('*-cycles.png')):
        z.write(path,'comparisons/'+path.name)
    z.writestr('README.md',Path('README.md').read_text().replace('](player/index.html)','](Casa.html)').replace('[player/index.html](Casa.html)','[Casa.html](Casa.html)'))
    z.writestr('index.html',Path('index.html').read_text().replace('href="player/index.html"','href="Casa.html"'))
    for image in ('room','chair','bedroom'):
        z.write(out/f'{image}.jpg',f'preview/{image}.jpg')
    for path in sorted(out.glob('*-*-pair.jpg')):
        z.write(path,'preview/'+path.name)
    z.write('preview/bed-adaptive.png','preview/bed-adaptive.png')
    z.write('source/bed.glb','source/bed.glb')
    inventory=Path('package-files.txt')
    names=inventory.read_text() if inventory.exists() else sp.check_output(['git','ls-files'],text=True)
    z.writestr('package-files.txt',names)
    for name in names.splitlines():
        if name.startswith('source/bed.glb.') or name in z.namelist() or name.startswith(('assets/','build/','preview/','player/')):continue
        z.write(name,name)
verify(file)
