from pathlib import Path
import json
from PIL import Image
def prepare():
    out=Path('out')
    count=json.loads((out/'images.json').read_text())
    if not count:Image.new('RGB',(1,1),'white').save(out/'layer0.png')
    side=1
    if count:
        side=min(2048,max(max(Image.open(out/f'image{i}').size) for i in range(count)))
    files=[]
    for i in range(max(count,1)):
        p=out/f'image{i}'
        dest=out/f'layer{i}.png'
        if count:
            im=Image.open(p)
            if im.size==(side,side) and im.format=='JPEG':files.append((p.name,'jpeg'))
            else:files.append((dest.name,'png'))
            im.convert('RGB').resize((side,side),Image.Resampling.LANCZOS).save(dest,compress_level=2)
        else:files.append((dest.name,'png'))
    return side,files
