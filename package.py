"""Run from the repository root after make && make check."""
from pathlib import Path
import zipfile, subprocess as sp, hashlib
out=Path('out')
bundle=out/'Casa-Spatial.bundle'
sp.run(['git','bundle','create',str(bundle),'--all'],check=True)
sp.run(['git','bundle','verify',str(bundle)],check=True)
file=out/'Casa_Step3_2.zip'
with zipfile.ZipFile(file,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for name in ['Casa.html','Casa-Spatial.bundle','hall.jpg','room.jpg']:
        z.write(out/name,name)
    for name in sp.check_output(['git','ls-files'],text=True).splitlines():
        if name.startswith(('build/','preview/')):continue
        z.write(name,name if name=='README.md' else 'src/'+name)
with zipfile.ZipFile(file) as z:
    assert z.testzip() is None
print('SHA-256',hashlib.sha256(file.read_bytes()).hexdigest())

