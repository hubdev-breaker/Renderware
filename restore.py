"""Reassemble the large example files stored as parts in a source checkout."""
from pathlib import Path
import hashlib, json
root=Path(__file__).resolve().parent
for name,(count,sha) in json.loads((root/'parts.json').read_text()).items():
    dest=root/name
    if dest.is_file():
        if hashlib.sha256(dest.read_bytes()).hexdigest()!=sha:
            print('Preserved modified file:',name)
        continue
    data=b''.join((root/f'{name}.{i:02}').read_bytes() for i in range(count))
    if hashlib.sha256(data).hexdigest()!=sha:
        raise ValueError('Invalid parts: '+name)
    with dest.open('xb') as f:f.write(data)
    print(name)
