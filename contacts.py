"""Measure the baked direct-light profile and an opaque shadow control in linear RGB."""
from pathlib import Path
import numpy as np,json
from PIL import Image
out=Path('out')
src=np.load(out/'local-DIRECT.npy')
opaque=np.load(out/'local-opaque.npy')
decoded=(2**(np.asarray(Image.open(out/'local.png'),dtype='f')[:1024]*(1/32))-1)/32
def measure(field,x,y,length):
    # 16 scanlines through the contact to a fully illuminated region.
    profile=field[y-8:y+8,x:x+length].mean(axis=0)@np.array([.2126,.7152,.0722])
    low=profile[:10].mean();high=profile[-10:].mean()
    norm=np.maximum.accumulate((profile-low)/(high-low))
    p=np.interp([.1,.9],norm,np.arange(length))
    return dict(width_mm=round(float(p[1]-p[0])/0.86,3),contrast=round(float(1-low/high),5))
measurements={}
for name,x,y,length in [('glass',125,825,96),('brass',125,560,96),('bowl',234,690,82)]:
    measurements[name]=dict(x=x,y=y,n=length,cycles=measure(src,x,y,length),packed=measure(decoded,x,y,length))
def patch(a):return np.round(a[760:785,70:110].mean((0,1)).astype(float),6).tolist()
measurements['outside_glass_base']=dict(transparent=patch(src),opaque=patch(opaque),packed=patch(decoded))
(out/'contacts.json').write_text(json.dumps(measurements,indent=2))
print(measurements)
