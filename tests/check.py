"""Check the shipping payloads without launching a browser."""
from pathlib import Path
import base64,json,sys,subprocess,re,io
from PIL import Image
import numpy as np

def check(path):
    html=path.read_text()
    assert not re.search(r'<(?:script|link|img) [^>]*(?:src|href)="(?:https?:|//)',html)
    data=json.JSONDecoder().raw_decode(html.split('const assets=',1)[1])[0]
    code=html.split('<script>',1)[1].split('</script>',1)[0]
    subprocess.run(['node','--check'],input=code,text=True,check=True)
    declared=set(re.findall(r' id="([^"]+)"',html))
    used=set(re.findall(r"""el\(['"]([^'"]+)['"]\)""",code.split('const el=id=>',1)[1]))
    assert not used-declared,used-declared
    indices=np.frombuffer(base64.b64decode(data['index']),'<u'+str(data['indexSize']))
    mesh=np.frombuffer(base64.b64decode(data['mesh']),np.uint8).reshape(-1,44)
    assert np.isfinite(mesh[:,:40].copy().view('<f4')).all()
    cursor=0
    for start,count,x,y,z,r,gate,base in sorted(data['draws']):
        assert start==cursor*data['indexSize'] and count%3==0 and r>0
        part=indices[cursor:cursor+count].astype('i8')+base
        assert part.min()>=0 and part.max()<len(mesh)
        assert (gate!='local') or data['localFS'] and data['localMap']
        cursor+=count
    assert cursor==len(indices)
    for tile in data['tiles']:
        with Image.open(io.BytesIO(base64.b64decode(tile.split(',')[1]))) as im:
            assert im.size==(data['side'],)*2
            im.verify()
    for view in data['refs']:
        assert 'reference' in data['views'][int(view)]
    for k in ['fs','adaptiveFS','compactFS','combinedFS']:
        assert data[k].keys()==data['profiles'].keys()
    print(path.name,len(data['views']),'cameras',len(data['draws']),'batches',len(indices)//3,'triangles',len(mesh),'vertices',len(data['tiles']),'layers',len(data['refs']),'references')
if __name__=='__main__':
    for name in sys.argv[1:]:check(Path(name))
