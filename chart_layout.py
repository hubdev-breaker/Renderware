"""Separate rectangular charts from externally unwrapped blocks by UV geometry."""
import numpy as np,json

def layout(out,v,f,n):
    at=0
    keep=np.ones(len(f),bool)
    regions=[]
    for name,count in json.loads((out/'geometry.json').read_text()).items():
        ids=f[at:at+count].ravel()
        p=v[ids,6:8]*n
        # The rectangle packer puts each chart's corners at texel centres.
        # External UV blocks have their own padding, not rectangular islands.
        if not np.any(np.max(abs(p-.5-np.rint(p-.5)),axis=1)<1.e-4):
            x,y=np.maximum(0,np.floor(p.min(0)).astype(int)-3)
            a,b=np.minimum(n,np.ceil(p.max(0)).astype(int)+3)
            keep[at:at+count]=False
            regions.append((x,y,a,b))
        at+=count
    assert at==len(f)
    indices,remap=np.unique(f[keep],return_inverse=True)
    px=v[indices,6:8]*n
    for x,y,a,b in regions:
        if np.any((px[:,0]>=x)&(px[:,0]<a)&(px[:,1]>=y)&(px[:,1]<b)):
            raise ValueError('UV blocks overlap rectangular charts')
    return v[indices],remap.reshape(-1,3),regions
