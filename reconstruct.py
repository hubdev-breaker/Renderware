"""Fuse independent direct/indirect bakes in linear RGB, never camera images."""
from pathlib import Path
from PIL import Image
import numpy as np,json
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

def fuse(full,direct,indirect,v):
    # Regress direct lighting alone against solid-angle coverage. Indirect
    # bounce must remain at zero visibility. Fit per chart, never across seams.
    def avg(a):return gaussian_filter(a,(1.35,1.35,0),mode='nearest')
    h,w,_=full.shape
    def down(a):return a.reshape(h//2,2,w//2,2,-1).mean((1,3))
    def up(a):
        y,x=np.ogrid[:h,:w]
        coords=np.broadcast_arrays(y*.5-.25,x*.5-.25)
        return np.stack([map_coordinates(c,coords,order=1,mode='nearest') for c in a.transpose(2,0,1)],-1)
    x=down(v);mu=avg(x)
    var=np.maximum(0,avg(x*x)-mu*mu)
    directMean=avg(direct)
    cov=np.maximum(0,avg(direct*x)-directMean*mu)
    gain=cov/(var+1.e-4)
    # Use the second bake only if the local sun component agrees with the
    # 4K field. Protect unrelated contact edges with residual variance.
    ref=down(full)
    refMean=avg(ref)
    refCov=np.maximum(0,avg(ref*x)-refMean*mu)
    refVar=np.maximum(0,avg(ref*ref)-refMean*refMean)
    corr=np.clip(refCov**2/((var+.0001)*(refVar+.0004)),0,1)
    agreement=np.clip(1-abs(cov-refCov)/(refCov+1.e-5),0,1)
    gi=avg(indirect)
    giVar=np.maximum(0,avg(indirect*indirect)-gi*gi)
    base=np.maximum(0,directMean-gain*mu)+gi
    fitted=up(base)+up(gain)*v
    prediction=base+gain*x
    # Suppress noisy estimates and surfaces mixing several normals in one cell.
    reliability=1/(1+(refMean-avg(prediction))**2/(refVar+.0004)+giVar/(gi**2+.0004))
    weight=up(corr*agreement*reliability)
    return full+weight*(fitted-full)

def diagnostics(root):
    # The viewer's isolated passes use smaller, linear-averaged previews.
    for name in ('direct','indirect'):
        f=np.load(root/(name+'.npy')).astype('f')
        h,w,_=f.shape
        f=f.reshape(h//2,2,w//2,2,3).mean((1,3))
        enc=np.clip(np.rint(np.log2(1+np.maximum(f,0))*51),0,255).astype('u1')
        Image.fromarray(enc).save(root/(name+'.png'))

def bake(root):
    diagnostics(root)
    light=np.array(Image.open(root/'light.png'))
    v=np.asarray(Image.open(root/'sun.png'))
    d,i=(np.load(root/(name+'.npy'),mmap_mode='r') for name in ('direct','indirect'))
    n=len(v)
    assert light.shape==(n,n,3) and d.shape==i.shape==(n//2,n//2,3)
    vertices=np.fromfile(root/'mesh','<f4').reshape(-1,14)
    faces=np.fromfile(root/'index','<u4').reshape(-1,3)
    uv,rev=np.unique(vertices[:,6:8],axis=0,return_inverse=True)
    face=rev.ravel()[faces]
    count,labels=connected_components(coo_matrix((np.ones(face.size,'b'),(face.ravel(),face[:,[1,2,0]].ravel())),(len(uv),)*2),directed=False)
    p=uv*n-.5
    lo=np.full((count,2),n);hi=np.zeros_like(lo)
    np.minimum.at(lo,labels,np.rint(p).astype(int));np.maximum.at(hi,labels,np.rint(p).astype(int))
    # Use only verified rectangular UV charts with half-texel-aligned corners.
    valid=np.ones(count,bool);valid[labels[np.max(abs(p-p.round()),1)>.001]]=False
    area=np.bincount(labels[face[:,0]],weights=abs(np.linalg.det(np.diff(p[face],axis=1)))*.5,minlength=count)
    valid&=np.abs(area-np.prod(hi-lo,axis=1))<.5
    before=light.copy()
    charts=0
    for (a,b),(c,e) in zip(lo[valid],hi[valid]):
        x,y=a+a%2,b+b%2
        u,t=c+1-(c+1)%2,e+1-(e+1)%2
        if min(u-x,t-y)<12:continue
        mask=v[y:t,x:u]
        if np.ptp(mask)==0:continue
        region=np.s_[y//2:t//2,x//2:u//2]
        full=np.exp2(light[y:t,x:u].astype('f')/51)-1
        val=fuse(full,d[region].astype('f'),i[region].astype('f'),mask[...,None].astype('f')/255)
        # Fade the fit at chart boundaries. Never change reserved gutters.
        Y,X=np.ogrid[:t-y,:u-x]
        f=np.clip(np.minimum(np.minimum(X,u-x-1-X),np.minimum(Y,t-y-1-Y))/3,0,1)
        dst=full+(val-full)*f[...,None]
        light[y:t,x:u]=np.clip(np.rint(51*np.log2(1+dst)),0,255).astype('u1')
        charts+=1
    assert np.isfinite(d).all() and np.isfinite(i).all()
    report=dict(processed_charts=charts,changed_texels=int((before!=light).any(2).sum()),size=n,
                guide_size=n//2,direct_mean=d.mean((0,1),dtype='d').tolist(),indirect_mean=i.mean((0,1),dtype='d').tolist())
    (root/'transport.json').write_text(json.dumps(report,indent=2))
    Image.fromarray(light).save(root/'light.png',compress_level=4)
    print(report)
if __name__=='__main__':bake(Path('out'))
