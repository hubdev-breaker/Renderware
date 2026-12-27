"""Tileable material grain and hand composed landscape textures."""
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy.ndimage import map_coordinates,gaussian_filter
from pathlib import Path
from random import Random
out=Path('out')
N=1024
rng=np.random.default_rng(213)
r=Random(526);u=r.uniform
y,x=np.indices((N,N),dtype='f')/N
def noise(a,b=None,X=x,Y=y):
    b=b or a
    n=rng.normal(size=(b,a)).astype('f')
    return map_coordinates(n,[Y*b,X*a],order=3,mode='grid-wrap')
fine=noise(930)
warp=y+.012*noise(3,6)+.002*noise(8,13)+.0007*noise(14,27)
wood=15*noise(3,36,x,warp)+12*noise(6,180,x,warp)+14*noise(13,522,x,warp)+7*fine
wood-=24*np.maximum(0,noise(28,710,x,warp)-.83)
wall=5*noise(4)+4*noise(15)+4*noise(47)+4*noise(141)+7*noise(361)+8*fine
stone=6*noise(7)+6*noise(28)+5*noise(77)+11*noise(215)+11*fine
stone-=63*np.maximum(0,noise(384)+.46*noise(93)-1.48)
leather=9*noise(6)+6*noise(27)+9*noise(135)+10*fine-23*np.maximum(0,noise(300)-1)
cloth=23*np.sin(2*np.pi*(66*y+.09*noise(26)))+22*np.cos(2*np.pi*(93*x+.09*noise(32)))+13*noise(8,205)+18*fine
for i,z in enumerate([wall,wood,stone,leather,cloth]):
    Image.fromarray(np.uint8(np.clip(128+z,0,255))).save(out/f't{i}.jpg',quality=91)

# Unpack the four source swatches into the Blender texture slots.
import subprocess
for slot,u,v in [(3,3,3),(1,630,3),(5,3,630),(6,630,630)]:
    subprocess.run(['convert','source/surfaces.png','-crop',f'620x620+{u}+{v}','+repage','-resize','1024x1024','-quality','95',str(out/f't{slot}.jpg')],check=True)
