"""Build a compact player download and the offline archive with source and tests."""
from pathlib import Path
import zipfile, subprocess as sp, hashlib,sys
out=Path('out')
def verify(path):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None and z.read('Casa.html')==(out/'Casa.html').read_bytes()
    print(path.name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest())
player=out/'Casa_3.13.zip'
with zipfile.ZipFile(player,'w',zipfile.ZIP_DEFLATED,6) as z:
    z.write(out/'Casa.html','Casa.html')
verify(player)
if '--player' in sys.argv:sys.exit()
kit=out/'Adaptive_Radiance_3.13.zip'
with zipfile.ZipFile(kit,'w',zipfile.ZIP_DEFLATED,6) as z:
    for name in ['RADIANCE.md','radiance_atlas.py','radiance_demo.py','test_atlas.py']:
        z.write(name,name)
with zipfile.ZipFile(kit) as z:assert z.testzip() is None
file=out/'Renderware_3.13.zip'
with zipfile.ZipFile(file,'w',zipfile.ZIP_DEFLATED,6) as z:
    for name in ['Casa.html','Materiais.html','Casa.blend']:
        z.write(out/name,name)
    z.write('assets/Casa.blend','assets/Casa.blend')
    for name in ['direct.png','indirect.png','light.png','field.png','sun.png','distance.png','volume.json','lighting.json','local.png','page.json']:
        z.write(out/name,'assets/'+name)
    for path in sorted(out.glob('*-cycles.png')):
        z.write(path,'comparisons/'+path.name)
    z.writestr('README.md',Path('README.md').read_text().replace('](player/index.html)','](Casa.html)').replace('[player/index.html](Casa.html)','[Casa.html](Casa.html)'))
    z.writestr('index.html',Path('index.html').read_text().replace('href="player/index.html"','href="Casa.html"'))
    for path in sorted(Path('preview').iterdir()):
        if path.is_file():z.write(path,path.as_posix())
    z.write('source/bed.glb','source/bed.glb')
    inventory=Path('package-files.txt')
    names=inventory.read_text() if inventory.exists() else sp.check_output(['git','ls-files'],text=True)
    z.writestr('package-files.txt',names)
    for name in names.splitlines():
        if name.startswith('source/bed.glb.') or name in z.namelist() or name.startswith(('assets/','build/','preview/','player/')):continue
        z.write(name,name)
verify(file)
