from pathlib import Path
from scipy.ndimage import gaussian_filter
from PIL import Image
import numpy as np, json, ctypes as C, math,os
from compiler.materials.layers import prepare
prepare()
out=Path('out')
size=int(os.environ['RW_SIZE'])
def encode(name,a):
    Image.fromarray(np.clip(np.rint(np.log2(1+32*np.maximum(a,0))*25.5),0,255).astype('u1')).save(out/(name+'.png'),compress_level=3)
from compiler.lighting.seams import links,equalize
seam_pairs=links(out,size)
print("Smooth seam pairs",len(seam_pairs),flush=True)
total=np.zeros((size,size,3),'f')
for key,sigma in [('direct',.92),('indirect',1.86)]:
    a=np.nan_to_num(np.load(out/(key+'.npy')).astype('f'),posinf=31.)
    bounded=np.minimum(a,gaussian_filter(a,(1,1,0))*3+.04)
    clean=gaussian_filter(bounded,(sigma,sigma,0))
    # Restore high-contrast boundaries while filtering low-variance transport.
    y=bounded@np.array([.213,.715,.072],dtype='f')
    mu=clean@np.array([.213,.715,.072],dtype='f')
    var=np.maximum(0,gaussian_filter(y*y,sigma)-mu*mu)
    clean+=(bounded-clean)*(var/(var+(.015+.12*mu)**2))[:,:,None]
    equalize(clean,seam_pairs)
    total+=clean
    encode(key,clean)
encode('light',total)
if json.loads(Path('scene.json').read_text()).get('work',{}).get('kind')=='lights':
    print('Reusing static distance and solar visibility')
    raise SystemExit(0)
sun=json.loads((out/'scene.json').read_text())['sun']
mask=np.zeros((size,size),'u1')
if any(sun['energy']):
    lib=C.CDLL(str(out/'sunlight.so'))
    lib.sunlight.argtypes=[C.c_int,C.c_int]+[C.c_void_p]*4+[C.c_float,C.c_void_p,C.c_int]
    lib.sunlight.restype=None
    V=np.fromfile(out/'mesh','<f4').reshape(-1,14)
    F=np.fromfile(out/'index','<u4').reshape(-1,3)
    cast=np.fromfile(out/'casters','u1')
    light=np.array(sun['L'],'f')
    if (cast&1).any():
        lib.sunlight(size,len(F),V.ctypes.data,F.ctypes.data,cast.ctypes.data,light.ctypes.data,math.tan(sun['angle']/2),mask.ctypes.data,0)
    else:mask.fill(255)
Image.fromarray(mask).save(out/'sun.png')
