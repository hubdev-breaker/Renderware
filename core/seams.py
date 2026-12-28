"""Join diffuse irradiance only across smooth, coincident edges of the same material."""
import numpy as np

def links(folder,size):
    vertices=np.fromfile(folder/'mesh','<f4').reshape(-1,14)
    faces=np.fromfile(folder/'index','<u4').reshape(-1,3)
    faces=faces[(np.fromfile(folder/'casters','u1')&2)==0]
    # Boundary edges in the packed corner mesh. UV cuts split vertex records.
    e=np.sort(np.stack((faces,np.roll(faces,1,axis=1)),axis=2).reshape(-1,2),axis=1)
    _,first,count=np.unique(e.copy().view('V8'),return_index=True,return_counts=True)
    e=e[first[count==1]]
    # Never average hard normals, ambiguous boundaries or coincident unrelated slots.
    keys=np.ascontiguousarray(vertices[:,[0,1,2,3,4,5,13]])
    _,ids=np.unique(keys.view('V28').ravel(),return_inverse=True)
    ids=ids.ravel()[e]
    swap=ids[:,0]>ids[:,1]
    e[swap]=e[swap,::-1]
    pair=np.sort(ids,axis=1)
    order=np.lexsort((pair[:,1],pair[:,0]))
    match=(np.diff(pair[order],axis=0)==0).all(axis=1)
    if not match.any():return np.empty((0,2),np.int64)
    rows=np.flatnonzero(match & ~np.r_[False,match[:-1]] & ~np.r_[match[1:],False])
    uv=vertices[e[order[rows[:,None]+[0,1]]],6:8]*size-.5
    uv=uv[(abs(uv[:,0]-uv[:,1])>.01).any(axis=(1,2))]
    if not len(uv):return np.empty((0,2),np.int64)
    steps=np.ceil(np.linalg.norm(uv[:,:,1]-uv[:,:,0],axis=2).max(axis=1)*1.5).astype(int)+1
    index=np.repeat(np.arange(len(uv)),steps)
    t=(np.arange(len(index))-np.repeat(np.cumsum(steps)-steps,steps))/np.maximum(1,steps[index]-1)
    pts=uv[index,:,0]+(uv[index,:,1]-uv[index,:,0])*t[:,None,None]
    p=np.clip(np.rint(pts).astype(int),0,size-1)
    ij=p[:,:,1]*size+p[:,:,0]
    ij=ij[ij[:,0]!=ij[:,1]]
    return np.unique(ij,axis=0)

def equalize(rgb,pairs):
    if not len(pairs):return
    data=rgb.reshape(-1,3)
    value=data[pairs].mean(axis=1)
    ids,rev,n=np.unique(pairs.ravel(),return_inverse=True,return_counts=True)
    sums=np.zeros((len(ids),3))
    np.add.at(sums,rev.ravel(),np.repeat(value,2,axis=0))
    data[ids]=sums/n[:,None]
