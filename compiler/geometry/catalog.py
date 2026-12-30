"""Per-draw labels, bounds, slots and matching concave UV edges."""
import numpy as np
import base64,itertools

def describe(assets,labels):
    v=np.frombuffer(base64.b64decode(assets['mesh']),'u1').reshape(-1,44)
    a=v[:,:40].copy().view('<f4')
    size=assets['indexSize']
    indices=np.frombuffer(base64.b64decode(assets['index']),'<u%d'%size)
    order={d[0]:i for i,d in enumerate(sorted(assets['draws']))}
    rows=[];matches={}
    for offset,n,*_,gate,base in assets['draws']:
        i=offset//size
        f=indices[i:i+n].astype('i4').reshape(-1,3)+base
        slots=np.unique(v[f[:,0],43]).tolist()
        label=labels[order[offset]]
        rows.append(dict(label=label['name'],extent=(np.ptp(a[f.reshape(-1),:3],axis=0)*.5).tolist(),slots={str(k):label['slots'].get(str(k),str(k)) for k in slots}))
        if gate=='local':continue
        p=a[f,:3]
        large=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)>.08
        for tri in f[large]:
            t=a[tri]
            if min(t[0,3:6]@t[1,3:6],t[0,3:6]@t[2,3:6])<.999:continue
            for j in range(3):
                x,y,z=np.roll(t,j,axis=0)
                if np.linalg.norm(x[:3]-y[:3])<.35:continue
                if tuple(x[:3])>tuple(y[:3]):x,y=y,x
                key=tuple(np.rint(np.r_[x[:3],y[:3]]*10000))+tuple(v[tri[0],40:])
                matches.setdefault(key,[]).append((x,y,z))
    borders=[]
    for group in matches.values():
        for pair in itertools.combinations(group,2):
            (x,y,z),(d,e,f)=pair
            if abs(x[3:6]@d[3:6])>.025:continue
            if min((z[:3]-x[:3])@d[3:6],(f[:3]-d[:3])@x[3:6])<.08:continue
            borders.append(np.array(pair)[:,:,6:8].tolist())
    return dict(catalog=rows,borders=borders)
