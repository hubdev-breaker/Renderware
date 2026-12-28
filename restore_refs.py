"""Unpack only comparison images. These never supply radiance to the renderer."""
import base64,json,shutil
from pathlib import Path
out=Path('out')
if Path('comparisons').exists():
    for path in Path('comparisons').glob('*-cycles.png'):shutil.copyfile(path,out/path.name)
else:
    for key in ('refs','close'):
        data=Path('player',key+'.js').read_text()
        for name,url in json.loads(data.split('=',1)[1][:-1]).items():
            if not name.isalpha() or not url.startswith('data:image/png;base64,'):raise ValueError(name)
            (out/(name+'-cycles.png')).write_bytes(base64.b64decode(url.split(',')[1],validate=True))
