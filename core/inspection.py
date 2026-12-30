"""Compile per-draw picking data and paired, concave, same-finish UV borders."""
import numpy as np
import base64,json,itertools
from pathlib import Path

def describe(assets,lighting,aux,labels,recipes):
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
    if any(int(i)>=len(lighting["materials"]) for i in recipes):raise ValueError("Unknown finish material")
    for i,m in enumerate(lighting['materials']):
        micro=m.get('surfaceDetail')
        kind=recipes.get(str(i)) or (('woven' if micro[0] else 'mineral') if micro else None)
        if kind:
            if 'rmTile' in m:raise ValueError('Map already present')
            m['recipe']=kind
    return dict(catalog=rows,lighting=lighting,aux=aux,borders=borders)

def player(root=Path('.')):
    html=(root/'player.html').read_text()
    for tag,file in [('HUD','visor.html'),('MOTION','motion.js'),('LOADER','loader.js'),('RUNTIME','runtime.js'),('VISOR','visor.js'),('GIZMO','gizmo.js'),('OUTLINE','outline.js'),('HYBRID','hybrid.js'),('LIGHTING','lighting.js')]:
        html=html.replace('__'+tag+'__',(root/file).read_text())
    return html

def detail_table(materials):
    rows=[]
    for m in materials:
        name=m.get('recipe')
        scale=m['surfaceDetail'][0]/40 if name=='woven' and 'surfaceDetail' in m else 2.4
        rows.append([float([None,'grain','pebble','mineral','woven'].index(name)-1),0. if name=='grain' else scale])
    return rows

def surfaces(assets):
    """Linear periodic slopes, roughness offsets and micro-cavity, independent of color."""
    from scipy.ndimage import gaussian_filter,distance_transform_edt
    size=256
    y,x=np.mgrid[:size,:size]
    rng=np.random.default_rng(315)
    def noise(s):
        a=gaussian_filter(rng.standard_normal(x.shape),s,mode='wrap')
        return a/a.std()
    def pack(h,gloss,scale):
        dy,dx=[(np.roll(h,1,j)-np.roll(h,-1,j))*.5 for j in (0,1)]
        cavity=np.maximum(0,gaussian_filter(h,2,mode='wrap')-h)
        a=np.stack([.5+.5*dx*scale,.5+.5*dy*scale,.5+.033*gloss-.038*h,1.-.04*cavity],2)
        return np.rint(255*np.clip(a,0,1)).astype('u1')
    grain=pack(.54*noise((1,15))+.23*noise((.6,6))+.13*noise(.8),noise((3,24)),.22)
    points=rng.uniform(size=x.shape)>.017
    d=distance_transform_edt(np.tile(points,(3,3)))[size:-size,size:-size]
    pebble=pack(.65*np.cos(np.minimum(d*.54,np.pi))+.24*noise(.75),noise(3),.24)
    mineral=pack(.33*noise(1.3)+.26*noise(.7),noise(5),.09)
    u=x*(2*np.pi*40/size)+.34*noise(11)
    v=y*(2*np.pi*42/size)+.32*noise(9)
    woven=pack(.38*(np.sin(u)+np.sin(v))+.45*np.cos(.5*u)*np.cos(.5*v)+.1*noise(.8),noise((2,8)),.22)
    assets['surfaceData']=base64.b64encode(np.stack([grain,pebble,mineral,woven]).tobytes()).decode()

def seam_patches(assets):
    """Reconcile short strips only on matching material returns, in linear light."""
    import io
    from PIL import Image
    fixes={}
    for key in ['map','mapSmall','indirect']:
        fixes[key]=[]
        if not assets['borders']:continue
        im=np.array(Image.open(io.BytesIO(base64.b64decode(assets[key].split(',')[1]))).convert('RGB'))
        size=len(im)
        scale=25.5 if assets['lighting'].get('curve')==32 else 51.
        lut=np.exp2(np.arange(256)/scale)-1
        for pair in assets['borders']:
            p=np.array(pair)*size-.5
            vec=p[:,1]-p[:,0]
            lens=np.linalg.norm(vec,axis=1)
            if min(lens)<10:continue
            t=np.linspace(.008,.992,int(max(lens)*1.55))
            st=p[:,0,None]+vec[:,None]*t[None,:,None]
            perp=vec[:,::-1]*[-1,1]/lens[:,None]
            perp*=np.sign(((p[:,2]-p[:,0])*perp).sum(1))[:,None]
            def ids(d):
                xy=np.clip(np.rint(st+d*perp[:,None]).astype(int),0,size-1)
                return xy[:,:,1],xy[:,:,0]
            anchor=lut[im[ids(0)]]
            mean=anchor.mean(0)
            delta=np.abs(anchor[0]-anchor[1]).mean(1)
            gain=np.clip(1.-delta/(.09*(51/scale)**5+.85*mean.mean(1)),0,1)[:,None]**.5
            radius=max(1,int(round(size*8/4096)))
            for d in range(radius,-1,-1):
                ij=ids(d)
                old=lut[im[ij]]
                accept=np.abs(old-anchor).mean(2)<.05*(51/scale)**5+.42*mean.mean(1)
                w=.99*np.cos(1.57*d/(radius+1))**2
                val=old+(mean-old)*gain*w*accept[:,:,None]
                im[ij]=np.rint(np.log2(1+val)*scale).astype('u1')
            bounds=np.stack([ids(0),ids(radius)])
            for i in (0,1):
                y,x=bounds[:,:,i].min((0,2)).tolist()
                b,r=(bounds[:,:,i].max((0,2))+1).tolist()
                fixes[key].append([x,y,r-x,b-y,base64.b64encode(im[y:b,x:r].tobytes()).decode()])
    assets['patches']=fixes
