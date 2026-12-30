"""Compact per-surface samples used by the differential transport worker."""
import numpy as np
from PIL import Image

def raster(v,tri,side):
    # Rasterise in UV space at pixel centres. Process bounded batches even for
    # triangles spanning an entire page. Zero-area islands carry no transport.
    t=v[tri,6:8]*side-.5
    lo=np.maximum(np.ceil(t.min(1)).astype(int),0)
    extent=np.maximum(0,np.minimum(np.floor(t.max(1)).astype(int)+1,side)-lo)
    count=extent.prod(1)
    dst=np.full((side*side,14),0.,'f')
    owner=np.full(side*side,-1,'i')
    for k in range(0,len(tri),2048):
        ids=np.arange(k,min(len(tri),k+2048))
        ids=ids[count[ids]>0]
        if not len(ids):continue
        ix=np.repeat(ids,count[ids])
        rel=np.arange(len(ix))-np.repeat(np.cumsum(count[ids])-count[ids],count[ids])
        x=lo[ix,0]+rel%extent[ix,0]
        y=lo[ix,1]+rel//extent[ix,0]
        a,b,c=t[ix].transpose(1,0,2)
        u=b-a;w=c-a
        d=u[:,0]*w[:,1]-u[:,1]*w[:,0]
        with np.errstate(divide='ignore',invalid='ignore'):
            s=((x-a[:,0])*w[:,1]-(y-a[:,1])*w[:,0])/d
            h=((y-a[:,1])*u[:,0]-(x-a[:,0])*u[:,1])/d
        use=(s>=-1e-6)&(h>=-1e-6)&(s+h<=1.000001)
        ij=y[use]*side+x[use]
        p,q,r=v[tri[ix[use]]].transpose(1,0,2)
        dst[ij]=p+(q-p)*s[use,None]+(r-p)*h[use,None]
        owner[ij]=ix[use]
    return dst,owner

def reflectance_map(path,srgb=False,gamma=1):
    # Integrate in linear space. Averaging encoded texels loses energy.
    with Image.open(path) as im:
        data=np.asarray(im.convert('RGB'))
    x=np.arange(256,dtype='f')/255
    lut=np.where(x<.04045,x/12.92,((x+.055)/1.055)**2.4) if srgb else x**gamma
    return np.stack([np.asarray(Image.fromarray(lut[ch]).resize((64,64),Image.Resampling.BOX))
                     for ch in data.transpose(2,0,1)],axis=-1)

def texels(tex,a,scale=0):
    def sample(uv):
        x,y=(np.floor(uv*tex.shape[0]).astype(int)%tex.shape[0]).T
        return tex[y,x]
    if scale<=0:return sample(a[:,8:10]*[1,-1])
    # Mirrored projection in rest space, as in solidTexture.
    p=a[:,:3]*scale+[.27,.49,.71]
    st=np.minimum(1-np.abs(p%2-1),np.nextafter(1.,0.))
    w=a[:,3:6]**4
    w/=np.maximum(w.sum(axis=1,keepdims=True),1e-20)
    return sum(w[:,i:i+1]*sample(st[:,pair]) for i,pair in enumerate(((1,2),(0,2),(0,1))))

def samples(out,assets,side=320):
    mesh=np.fromfile(out/'mesh','<f4').reshape(-1,14)
    faces=np.fromfile(out/'index','<u4').reshape(-1,3)
    ids=np.empty(len(faces),'i')
    is_local=np.zeros(len(faces),bool)
    for i,(offset,n,*_,gate,base) in enumerate(assets['draws']):
        j=offset//assets['indexSize']//3
        ids[j:j+n//3]=i
        is_local[j:j+n//3]=gate=='local'
    field=assets['occluders']
    bounds=np.asarray(field['dim'])*field['cell']
    def page(local,width):
        take=np.flatnonzero(is_local==local)
        if not len(take):return b''
        attr,tid=raster(mesh,faces[take],width)
        inside=tid>=0
        owner=ids[take[tid[inside]]]
        if len(assets['draws'])>65535:raise ValueError('Receiver draw index exceeds 16 bits')
        labels=np.zeros(len(tid),'<u2')
        labels[inside]=owner+1
        a=attr[inside]
        xyz=np.rint(np.clip((a[:,:3]-field['origin'])/bounds,0,1)*65535).astype('<u2')
        n=a[:,3:6].astype('f')
        n/=np.maximum(np.abs(n).sum(axis=1,keepdims=True),1e-8)
        octa=np.where(n[:,2:3]>=0,n[:,:2],(1-np.abs(n[:,1::-1]))*np.where(n[:,:2]<0,-1,1))
        normals=np.rint((octa+1)*127.5).astype('u1')
        materials=assets['materials']['local' if local else 'main']
        color=np.zeros((len(a),3))
        for idx,m in enumerate(materials):
            t=np.rint(a[:,13]).astype(int)==idx
            if not t.any() or m.get('emit'):continue
            q=m.get('principled',{})
            # For a constant Principled surface the outer sampler index may
            # be a binding placeholder. Only use the authored albedo map.
            tile=(q or m).get('tile',-1)
            srgb=q.get('srgb',m.get('srgb',False))
            gamma=1 if q else m.get('gamma') or 1
            if tile>=0:
                tex=reflectance_map(out/f'layer{tile}.png',srgb,gamma)
                scale=0 if local else assets['render'].get('triplanar',{}).get(str(idx),0)
                rgb=texels(tex,a[t],scale)
            else:rgb=np.ones((int(t.sum()),3))
            if srgb or q or m.get('gamma'):c=rgb
            else:
                lum=rgb@[.2126,.7152,.0722]
                c=(a[t,10:13]/255.)**2*np.maximum(0,lum*m.get('gain',0)+m.get('offset',1))[:,None]
            diffuse=(1-q.get('metal',0))*(1-q.get('transmission',0))
            if 'rmTile' in m:
                # Packed occlusion/roughness/metalness uses linear blue.
                orm=reflectance_map(out/f"layer{m['rmTile']}.png")
                diffuse=diffuse*(1-texels(orm,a[t])[:,2:3])
            color[t]=c*q.get('color',[1]*3)*diffuse
        # The original radiosity is the control variate for visibility changes.
        if local:
            direct,indirect,_=np.split(np.asarray(Image.open(out/'local.png').convert('RGB')),3)
            E=((np.exp2(direct.astype('f')/32)-1)+(np.exp2(indirect.astype('f')/32)-1))/32
            val=E[np.minimum(E.shape[0]-1,(a[:,7]*E.shape[0]).astype(int)),np.minimum(E.shape[1]-1,(a[:,6]*E.shape[1]).astype(int))]
        else:
            img=np.asarray(Image.open(out/'filtered.png'))
            h,w=img.shape[:2]
            raw=img[np.clip((a[:,7]*h).astype(int),0,h-1),np.clip((a[:,6]*w).astype(int),0,w-1)].astype('f')
            curve=assets['lighting'].get('curve',1)
            val=(np.exp2(raw/(25.5 if curve==32 else 51))-1)/curve
        reflected=np.rint(255*np.sqrt(np.clip(color,0,.96))).astype('u1')
        light=np.clip(np.rint(np.log2(1+32*val)*25.5),0,255).astype('u1')
        return b''.join(x.tobytes() for x in (labels,xyz,normals,reflected,light))
    return dict(side=side,main=page(False,side),aux=page(True,side//2))
