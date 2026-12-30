"""Use the same surface samples for the static volume and runtime edits."""
import base64
import numpy as np

def stamp(t,grid,lo,cell,subcells=False):
    # Bucket triangles by size and sample the two edges in barycentric space.
    step=cell*.5 if subcells else cell
    sizes=np.linalg.norm(t-np.roll(t,1,axis=1),axis=-1).max(1)
    n=np.maximum(1,np.ceil(sizes/(step*.58)))
    bucket=np.ceil(np.log2(n)).astype(int)
    for group in np.unique(bucket):
        scale=2**int(group)
        u,w=np.tril_indices(scale+1)
        uv=np.stack([u-w,w],axis=1).astype('f')/scale
        f=t[bucket==group]
        chunk=max(1,250000//len(uv))
        for start in range(0,len(f),chunk):
            tri=f[start:start+chunk]
            p=tri[:,:1]+uv@(tri[:,1:]-tri[:,:1])
            x,y,z=((p.reshape(-1,3)-lo)/step).astype('i').T
            if subcells:
                bit=1<<((x&1)+2*(y&1)+4*(z&1))
                np.bitwise_or.at(grid,(z>>1,y>>1,x>>1),bit.astype('u1'))
            else:grid[z,y,x]=True

def per_draw(out,buffers,volume):
    p=np.fromfile(out/'mesh','<f4').reshape(-1,14)[:,:3]
    faces=np.fromfile(out/'index','<u4').reshape(-1,3)
    cast=(np.fromfile(out/'casters','u1')&1).astype(bool)
    grid=np.zeros(volume['dim'][::-1],'u1')
    result=[];masks=[]
    for offset,n,*_ in buffers['draws']:
        start=offset//buffers['indexSize']//3
        span=slice(start,start+n//3)
        grid.fill(False)
        stamp(p[faces[span][cast[span]]],grid,np.array(volume['lo']),volume['cell'],subcells=True)
        ids=np.flatnonzero(grid)
        masks.append(base64.b64encode(grid.ravel()[ids].tobytes()).decode())
        data=bytearray()
        prev=0
        for k in ids.tolist():
            n=k-prev
            while n>=128:
                data.append(128|(n&127));n>>=7
            data.append(n);prev=k
        result.append(base64.b64encode(data).decode())
    return dict(origin=volume['lo'],cell=volume['cell'],dim=volume['dim'],blocks=result,masks=masks)
