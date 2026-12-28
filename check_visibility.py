"""Compare the optimized draw lists against the entire scene at both portals."""
from pathlib import Path
import os
src=Path('verify.py').read_text().split('import json,sys')[0]
exec(src.replace('W,H=1080,720','W,H=312,208'))
poses=[v[:5] for v in json.loads(Path('views.json').read_text()).values()]
for y in (7.55,14.395):
    x=0 if y<10 else 1.55
    for j in range(24):
        poses.append([x+.13*sin(j),y-1.8+.16*j,1.47,.8*sin(.32*j),-.12])
    for j in range(16):
        poses.append([x,y+.83,.95,np.pi*j/8,-.26])
for pose in poses:
    os.environ.pop('NO_CULL',None)
    clipped=view('motion',*pose)
    os.environ['NO_CULL']='1'
    full=view('motion',*pose)
    assert np.array_equal(clipped,full),pose
print('Culling matches full scene at',len(poses),'views')
