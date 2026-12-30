"""Reconstruct diffuse irradiance once, before packing textures for WebGL."""
import numpy as np
from PIL import Image
from scipy.ndimage import uniform_filter

def decode(curve):
    return (np.exp2(np.arange(256,dtype='f')/(25.5 if curve==32 else 51))-1)/curve

def encode(a):
    return np.rint(np.minimum(255,np.log2(1+32*a)*25.5)).astype('u1')

def reconstruct(src,curve):
    # Use the same weight for all channels. Absolute tolerance follows the
    # input quantisation floor, relative tolerance falls off at high contrast.
    lut=decode(curve)
    out=np.empty_like(src)
    radii=[1,3,7,13] if len(src)>=2048 else [1,2,4]
    margin=sum(radii)
    for y in range(0,len(src),256):
        start=max(0,y-margin)
        a=lut[src[start:y+256+margin]]
        for r in radii:
            avg=np.empty_like(a)
            edge=np.zeros(a.shape[:2],'f')
            for j in range(3):
                v=a[:,:,j]
                m=avg[:,:,j]
                uniform_filter(v,2*r+1,output=m)
                variance=np.maximum(0.,uniform_filter(v*v,2*r+1)-m*m)
                np.maximum(edge,variance/(.010/curve**.5+.054*m)**2,out=edge)
            # The wide pass is restricted to quiet neighbourhoods.
            # Retain thin shadow edges even if they occupy few texels.
            if r>3:
                relative=np.max(np.abs(a-avg)/(.010/curve**.5+.054*avg),axis=2)
                np.maximum(edge,(relative*.56)**2,out=edge)
            w=1/(1+edge*edge)
            a+=(avg-a)*w[:,:,None]
        out[y:y+256]=encode(a[y-start:y-start+min(256,len(src)-y)])
    return out

def prepare_light(out,lighting):
    curve=lighting.get('curve',1)
    src=reconstruct(np.asarray(Image.open(out/'light.png').convert('RGB')),curve)
    Image.fromarray(src).save(out/'filtered.png')
    # Leave the source cache untouched, including its transfer function.
    for name in ('direct','indirect'):
        image=Image.open(out/(name+'.png')).convert('RGB')
        if curve!=32:image=Image.fromarray(encode(decode(curve))[np.asarray(image)])
        image.save(out/(name+'-view.png'))
    lighting['curve']=32
    return src


def diffuse_levels(out,lighting):
    src=prepare_light(out,lighting)
    n=len(src)
    if src.shape!=(n,n,3) or n%2 or n>4096:raise ValueError('Invalid transport size')
    half=n//2
    divider=25.5
    linear=np.exp2(np.arange(256,dtype='f')/divider)
    dst=np.zeros((half,half,3),'u1')
    for i in range(3):
        samples=linear[src[:,:,i]].reshape(half,2,half,2)
        dst[:,:,i]=np.rint(np.log2(samples.mean((1,3)))*divider).astype('u1')
    Image.fromarray(dst).save(out/'light-small.png')
    Image.open(out/'sun.png').resize((half,half),Image.Resampling.BOX).save(out/'sun-small.png')
    return n,half
