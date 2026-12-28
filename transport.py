"""Denoise light only. Keep UV islands isolated and retain hard sunlit edges."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,median_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image
out=Path('out')
N=4096
data=np.fromfile(out/'transport-final',dtype='f2').reshape(N,N,3).astype('f')
np.nan_to_num(data,copy=False,nan=0,posinf=16)
print('Bake levels',np.percentile(data[::5,::5,0],[0,25,50,75,99,100]))
verts=np.fromfile(out/'mesh','<f4').reshape(-1,14)
faces=np.fromfile(out/'index','<u4').reshape(-1,3)
# The glTF uses its native islands and Cycles edge extension inside one tile.
keep=verts[:,13]!=10
faces=faces[keep[faces[:,0]]]
assert np.all(keep[:keep.sum()])
verts=verts[keep]
# Split normals or material seams must not split a lighting island.
_,reps,inv=np.unique(verts[:,6:8],axis=0,return_index=True,return_inverse=True)
verts=verts[reps]
faces=inv[faces]
edges=coo_matrix((np.ones(faces.size,'b'),(faces.ravel(),faces[:,[1,2,0]].ravel())),shape=(len(verts),)*2)
count,labels=connected_components(edges,directed=False)
pix=np.rint(verts[:,6:8]*N-.5).astype('i')
lo=np.full((count,2),N);hi=np.zeros_like(lo)
np.minimum.at(lo,labels,pix);np.maximum.at(hi,labels,pix)
encoded=np.zeros((N,N,3),np.uint8)
sun=np.asarray(Image.open(out/'sun.png'))
# Polar UV rows converge to one physical vertex. Pool only valid samples
# near those poles instead of stretching black degenerate triangles across a cap.

def poles(y):
    take=pix[:,1]==y[labels]
    low=np.full((count,3),1e6);high=-low
    np.minimum.at(low,labels[take],verts[take,:3])
    np.maximum.at(high,labels[take],verts[take,:3])
    return (high-low).max(axis=1)<.0001
start,end=poles(lo[:,1]),poles(hi[:,1])
for i,((x,y),(a,b)) in enumerate(zip(lo,hi)):
    w=a+1-x;h=b+1-y
    assert x>=2 and y>=2 and a<N-2 and b<N-2
    # Match the 2px margin reserved by this scene's rectangular charts.
    raw=data[y:b+1,x:a+1]
    if w>=6:
        for polar,edge in [(start[i],raw),(end[i],raw[::-1])]:
            if not polar:continue
            cap=edge[:min(5,max(1,h//4))]
            good=cap[cap[:,:,0]>.012]
            if len(good):
                value=np.median(good,axis=0)
                cap[:]=np.where(cap[:,:,:1]<.009,value,cap)
                cap[0]=value
    def blur(A,sigma):
        return gaussian_filter(A,(sigma,sigma,0),mode='nearest')
    if h*w>=20:
        # Reject isolated indirect fireflies. Use a guided local linear estimator.
        base=blur(np.minimum(raw,9),.92)
        clean=np.minimum(raw,base*2.8+.045)
        L=clean.mean(axis=2,keepdims=True)
        mu=blur(L,2.35)
        variance=np.maximum(0,blur(L*L,2.35)-mu*mu)
        slope=variance/(variance+.062+.18*mu*mu)
        estimate=blur(clean,2.35)
        # Retain the sun boundary, even when the neighbour is dark.
        mask=blur(slope,.87)
        raw=estimate+mask*(blur(clean,.49)-estimate)
        # Reconstruct solar transitions using the same disc visibility as
        # specular. Regress only where Cycles and visibility agree locally.
        # Constant visibility leaves indirect/contact shadows untouched.
        guide=sun[y:b+1,x:a+1]
        if min(w,h)>=4 and np.ptp(guide)>0:
            g=guide[:,:,None].astype('f')/255.
            mean=blur(g,1.65)
            var=np.maximum(0,blur(g*g,1.65)-mean*mean)
            avg=blur(raw,1.65)
            cov=blur(raw*g,1.65)-avg*mean
            response=np.clip(cov/(var+.0006),0.,9.)
            variance=np.maximum(0,blur(raw*raw,1.65)-avg*avg)
            agree=(np.maximum(cov,0.)**2/((var+.0006)*(variance+.003))).mean(2,keepdims=True)
            weight=np.clip((agree-.35)*1.6,0.,.90)
            raw+=weight*(avg+response*(g-mean)-raw)
    # Avoid pinholes at UV poles where collapsed triangles have zero area.
    if min(w,h)>3:
        for i,j in [(0,1),(-1,-2)]:
            raw[i]=np.maximum(raw[i],raw[j]*.51)
            raw[:,i]=np.maximum(raw[:,i],raw[:,j]*.51)
    chunk=np.clip(np.rint(np.log2(np.maximum(raw,0)+1)*51.),0,255).astype('uint8')
    encoded[y-2:b+3,x-2:a+3]=np.pad(chunk,((2,2),(2,2),(0,0)),mode='edge')
tile=data[3072:,3072:]
clean=gaussian_filter(tile,(.57,.57,0))
encoded[3072:,3072:]=np.clip(np.rint(np.log2(1+np.maximum(clean,0))*51),0,255).astype('u1')
Image.fromarray(encoded).save(out/'light.png',compress_level=4)
print(count,'islands')
