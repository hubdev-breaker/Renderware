"""After evaluate.py, compare the four paths with the published Mesa 3.12 fixtures."""
from pathlib import Path
import json,hashlib
from PIL import Image
report=json.loads(Path('evaluation.json').read_text())
checks=0
for profile,fixtures in report['profiles'].items():
    for name,row in fixtures.items():
        for variant,key in [('dense','dense'),('compact','dense'),('atlas','atlas'),('both','atlas')]:
            path=Path('out')/profile/variant/(name+'.png')
            rgb=Image.open(path).convert('RGB')
            assert rgb.size==(1080,720)
            if hashlib.sha256(rgb.tobytes()).hexdigest()!=row['hashes'][key]:
                raise ValueError('Changed render '+str(path))
            checks+=1
assert checks==192
print(checks,'renders exactly match the 3.12 fixtures.')
