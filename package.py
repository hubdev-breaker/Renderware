"""Build a compact player download and the offline archive with source history."""
from pathlib import Path
import zipfile, subprocess as sp, hashlib,sys
out=Path('out')
def verify(path):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None and z.read('Casa.html')==(out/'Casa.html').read_bytes()
    print(path.name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest())
player=out/'Casa_3.8.zip'
with zipfile.ZipFile(player,'w',zipfile.ZIP_DEFLATED,6) as z:
    z.write(out/'Casa.html','Casa.html')
verify(player)
if '--player' in sys.argv:sys.exit()
bundle=out/'Renderware.bundle'
sp.run(['git','bundle','create',str(bundle),'--all'],check=True)
sp.run(['git','bundle','verify',str(bundle)],check=True)
file=out/'Renderware_3.8.zip'
with zipfile.ZipFile(file,'w',zipfile.ZIP_DEFLATED,6) as z:
    for name in ['Casa.html','Renderware.bundle','comparison.json','geometry.json','framing.json','stability-maximum.json','stability-medium.json','stability-light.json','noise.json']:
        z.write(out/name,name)
    z.write(out/'Casa.blend' if (out/'Casa.blend').exists() else 'assets/Casa.blend','assets/Casa.blend')
    for name in ['light.png','field.png','sun.png','distance.png','volume.json','lighting.json']:
        z.write(out/name,'assets/'+name)
    for path in sorted(out.glob('*-cycles.png')):
        z.write(path,'comparisons/'+path.name)
    for path in sorted(out.glob('*-*-pair.jpg')):
        z.write(path,'preview/'+path.name)
    z.write('source/bed.glb','source/bed.glb')
    for name in sp.check_output(['git','ls-files'],text=True).splitlines():
        if name.startswith('source/bed.glb.') or name in z.namelist() or name.startswith(('assets/','build/','preview/','player/')):continue
        z.write(name,name)
verify(file)
