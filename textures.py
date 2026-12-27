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
wall=9*noise(5)+6*noise(15)+4*noise(38)+4*noise(111)+6*noise(294)+6*fine
stone=8*noise(7)+6*noise(28)+5*noise(77)+8*noise(215)+9*fine
stone-=46*np.maximum(0,noise(384)+.46*noise(93)-1.48)
leather=9*noise(6)+6*noise(27)+9*noise(135)+10*fine-23*np.maximum(0,noise(300)-1)
cloth=14*np.sin(2*np.pi*(120*y+.16*noise(36)))+15*np.cos(2*np.pi*168*x)+8*noise(10,230)+13*fine
for i,z in enumerate([wall,wood,stone,leather,cloth]):
    Image.fromarray(np.uint8(np.clip(128+z,0,255))).save(out/f't{i}.jpg',quality=91)
def scene(garden):
    pic=Image.new('RGB',(N,N));p=ImageDraw.Draw(pic)
    def col(c,f):return tuple(int(a*f) for a in c)
    for j in range(N):
        f=j/N
        p.line((0,j,N,j),fill=(int(136+108*f),int(142+71*f),int(133+19*f)) if not garden else (229,233,211))
    for k in range(5):
        h=530+69*k
        p.polygon([(i,h+int(54*np.sin(i/175+k)+20*np.cos(i/73+k)+u(-4,4))) for i in range(0,N+5,3)]+[(N,N),(0,N)],[(123,114,92),(103,100,75),(90,90,55),(139,110,51),(73,66,32)][k])
    def tree(X,Y,s,base):
        p.line((X,Y,X+8*s,Y-300*s),fill=(56,43,23),width=max(1,int(22*s)))
        for _ in range(18):
            a=X+u(-144,144)*s;b=Y-u(172,415)*s
            p.line((X,Y-90*s,a,b),fill=(63,49,25),width=max(1,int(6*s)))
            for i in range(112):
                dx=r.gauss(0,37)*s;dy=r.gauss(0,33)*s;R=u(3,17)*s
                p.ellipse((a+dx,b+dy,a+dx+R*1.2,b+dy+R),fill=col(base,u(.6,1.32)*(1-dy/s/212)))
    if garden:
        for j in range(33):tree(u(0,1024),u(320,937),u(.55,1.2),r.choice([(130,146,60),(192,162,63),(77,110,48),(121,124,32)]))
    else:
        for i in range(54):tree(u(0,1024),u(641,753),u(.056,.19),(65,65,35))
        for j in range(9):tree(u(765,1050),u(710,865),u(.6,1.13),(59,57,30))
        for j in range(6):tree(u(0,168),u(835,1050),u(.31,.58),(58,55,24))
        p.polygon([(433,976),(486,835),(384,790),(515,732),(400,789),(509,838),(484,977)],fill=(146,116,66))
    rgb=np.asarray(pic.filter(ImageFilter.GaussianBlur(.66)),float)
    return Image.fromarray(np.uint8(np.clip(rgb+(wall*.51+fine*5)[:,:,None],0,255)))
for j in range(2):scene(j).save(out/f't{j+5}.jpg',quality=93)
# Filter irradiance within each chart. Keep direct sun sharply resolved.
a=np.fromfile(out/'light','u1').reshape(4096,4096,3)
rect=np.fromfile(out/'rect','i4').reshape(-1,4)
for X,Y,w,h in rect:
    region=a[Y:Y+h,X:X+w]
    if w*h>70:
        for channel,sigma in [(0,1.48),(2,.78)]:
            region[:,:,channel]=gaussian_filter(region[:,:,channel],sigma,mode='nearest')
    a[Y-2:Y+h+2,X-2:X+w+2]=np.pad(region,((2,2),(2,2),(0,0)),mode='edge')
Image.fromarray(a).save(out/'light.png',compress_level=5)

