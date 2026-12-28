"""Verify this checkout against the 3.8 RGB fixtures recorded from commit 9598c69."""
from pathlib import Path
import json,hashlib
from PIL import Image
report=json.loads(Path('research.json').read_text())
checks=0
for profile,fixtures in report['reference_rgb_sha256'].items():
    for name,expected in fixtures.items():
        for variant in ('dense','compact'):
            path=Path('out')/profile/variant/(name+'.png')
            rgb=Image.open(path).convert('RGB')
            assert rgb.size==(1080,720)
            if hashlib.sha256(rgb.tobytes()).hexdigest()!=expected:
                raise ValueError('Changed render '+str(path))
            checks+=1
assert checks==96
print(checks,'renders exactly match the 3.8 fixtures.')
