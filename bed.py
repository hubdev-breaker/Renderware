"""Read the single supplied binary glTF primitive, keeping its UV seams and PBR channels."""
import json,struct,subprocess
from pathlib import Path
import numpy as np
out=Path('out')
def load():
    data=Path('source/bed.glb').read_bytes()
    assert data[:4]==b'glTF'
    size=struct.unpack_from('<I',data,12)[0]
    doc=json.loads(data[20:20+size])
    def buf(i):
        v=doc['bufferViews'][i]
        a=28+size+v['byteOffset']
        return memoryview(data)[a:a+v['byteLength']]
    def attribute(i,n):
        a=doc['accessors'][i]
        dt={5126:'<f4',5125:'<u4'}[a['componentType']]
        return np.frombuffer(buf(a['bufferView']),dt).reshape(-1,n)
    primitive=doc['meshes'][0]['primitives'][0]
    attrs=primitive['attributes']
    p=attribute(attrs['POSITION'],3)[:,[0,2,1]]*[2.16,-2.16,2.16]+[-.27,17.83,.017]
    normal=attribute(attrs['NORMAL'],3)[:,[0,2,1]]*[1,-1,1]
    uv=attribute(attrs['TEXCOORD_0'],2)*[1,-1]+[0,1]
    return p,normal,uv,attribute(primitive['indices'],3),[buf(q['bufferView']) for q in doc['images']]
if __name__=='__main__':
    for i,raw in enumerate(load()[-1],7):
        subprocess.run(['convert','-','-resize','1024x1024!','-sampling-factor','4:4:4','-quality','96',str(out/f't{i}.jpg')],input=raw,check=True)
