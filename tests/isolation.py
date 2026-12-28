"""Run the entire compiler with only the minimal, unrelated fixture present."""
import tempfile,shutil,subprocess,sys,os,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def audit():
    for p in [root/'compile.py',*(root/'core').glob('*')]:
        if not p.is_file():continue
        match=re.search(r'(?i)\b(casa|room|hall|bedroom|bed|quarto|chair|glass|puxador|garrafa|tampo|cama|poltrona|windowPos|panelPos|objectsView)\b',p.read_text())
        if match:raise ValueError((p,match.group()))
def run():
    audit()
    with tempfile.TemporaryDirectory() as tmp:
        wd=Path(tmp)
        shutil.copytree(root/'core',wd/'core')
        shutil.copy(root/'compile.py',wd)
        for name in ['scene.json','unit.blend']:shutil.copy(root/'examples/fixture'/name,wd)
        shutil.copy(root/'tests/render.py',wd)
        def call(*args,**opts):
            return subprocess.run([sys.executable,*args],cwd=wd,env=dict(os.environ,**opts),check=True)
        call('compile.py','scene.json','unit.html','--size','256','--spp','4')
        call('compile.py','scene.json','cached.html','--cached')
        assert (wd/'unit.html').read_bytes()==(wd/'cached.html').read_bytes()
        for key in ('light','medium','maximum'):
            for i in range(4):
                call('render.py','unit.html','result',PROFILE=key,COMPACT=str(i%2),ADAPTIVE=str(i//2),SIZE='360x240')
        (wd/'transport'/'sun.png').write_bytes(b'corrupt')
        rejected=subprocess.run([sys.executable,'compile.py','scene.json','unit.html','--cached'],cwd=wd,capture_output=True)
        assert rejected.returncode and b'Invalid cached file' in rejected.stderr
        assert (wd/'unit.html').read_bytes()==(wd/'cached.html').read_bytes()
        print('PASS: independent compile, identical reuse, 12 variants, failed publication preserved')
if __name__=='__main__':run()
