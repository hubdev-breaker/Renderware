"""Run the entire compiler with only the minimal, unrelated fixture present."""
import json,tempfile,shutil,subprocess,sys,os,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def audit():
    for p in [root/'compile.py',*(file for folder in ('compiler','runtime','contracts','distribution','player','tools') for file in (root/folder).rglob('*') if '__pycache__' not in file.parts)]:
        if not p.is_file():continue
        match=re.search(r'(?i)\b(casa|aurea|áurea|atrium|salon|bergère|room|hall|bedroom|bed|quarto|chair|glass|puxador|garrafa|tampo|cama|poltrona|windowPos|panelPos|objectsView)\b',p.read_text())
        if match:raise ValueError((p,match.group()))
def run():
    audit()
    with tempfile.TemporaryDirectory() as tmp:
        wd=Path(tmp)
        for part in ('assets','compiler','contracts'):
            shutil.copytree(root/part,wd/part)
        shutil.copy(root/'compile.py',wd)
        for name in ['scene.json','unit.blend']:shutil.copy(root/'examples/fixture'/name,wd)
        shutil.copy(root/'tests/render.py',wd)
        def call(*args,**opts):
            return subprocess.run([sys.executable,*args],cwd=wd,env=dict(os.environ,**opts),check=True)
        call('compile.py','scene.json','scene-data.json','--data-only','--size','256','--spp','4')
        payload=json.loads((wd/'scene-data.json').read_text())
        assert not {'studio','refs'} & set(payload)
        for part in ('distribution','runtime','player'):
            shutil.copytree(root/part,wd/part)
        call('compile.py','scene.json','viewer.html','--no-inspector','--cached')
        viewer=(wd/'viewer.html').read_text()
        assert 'tools/inspector' not in viewer and 'id="vision"' not in viewer
        shutil.copytree(root/'tools',wd/'tools')
        call('-m','distribution.bundle','scene-data.json','unit.html','--manifest','scene.json')
        print('PASS: compiler alone, viewer without tools, independent publishing')
        call('compile.py','scene.json','cached.html','--cached')
        assert (wd/'unit.html').read_bytes()==(wd/'cached.html').read_bytes()
        for key in ('light','medium','maximum'):
            for i in range(4):
                call('render.py','unit.html','result',PROFILE=key,COMPACT=str(i%2),ADAPTIVE=str(i//2),SIZE='360x240')
        # Changing render options or cameras can reuse the transport. Neither
        # the reflection plane nor the detail must require a named mesh.
        spec=json.loads((wd/'scene.json').read_text())
        spec['render']={'detail':.76,'reflectionPlane':.08}
        spec['views'][0]['label']='cam </script> α'
        spec['views'].append({'pose':[3,1.2,1.7,.12,-.26],'label':'β'})
        (wd/'scene.json').write_text(json.dumps(spec))
        call('compile.py','scene.json','mirrored.html','--cached')
        assert 'cam </script>' not in (wd/'mirrored.html').read_text()
        call('render.py','mirrored.html','reflected',SIZE='480x320',MSAA='4')
        call('render.py','mirrored.html','plain',SIZE='480x320',MSAA='4',NO_REFLECTION='1')
        import numpy as np
        from PIL import Image
        for view in ('0','1'):
            diff=abs(np.asarray(Image.open(wd/f'reflected{view}.png'),int)-np.asarray(Image.open(wd/f'plain{view}.png'),int))
            assert diff.max()>3 and np.any(diff),diff.max()
            print('Independent plane',view,'changed pixels',int(np.any(diff,axis=2).sum()))
        spec['transport']['grid']=[2,2]
        (wd/'scene.json').write_text(json.dumps(spec))
        fail=subprocess.run([sys.executable,'compile.py','scene.json','unit.html','--cached'],cwd=wd,capture_output=True)
        assert fail.returncode and b'Stale transport' in fail.stderr
        assert (wd/'unit.html').read_bytes()==(wd/'cached.html').read_bytes()
        spec['transport']['grid']=[1,1]
        (wd/'scene.json').write_text(json.dumps(spec))
        (wd/'transport'/'sun.png').write_bytes(b'corrupt')
        rejected=subprocess.run([sys.executable,'compile.py','scene.json','unit.html','--cached'],cwd=wd,capture_output=True)
        assert rejected.returncode and b'Invalid cached file' in rejected.stderr
        assert (wd/'unit.html').read_bytes()==(wd/'cached.html').read_bytes()
        print('PASS: independent compile, identical reuse, 12 variants, failed publication preserved')
if __name__=='__main__':run()
