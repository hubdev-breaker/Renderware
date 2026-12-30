import numpy as np
import base64

def assign_recipes(lighting,recipes):
    if any(int(i)>=len(lighting["materials"]) for i in recipes):raise ValueError("Unknown finish material")
    for i,m in enumerate(lighting['materials']):
        micro=m.get('surfaceDetail')
        kind=recipes.get(str(i)) or (('woven' if micro[0] else 'mineral') if micro else None)
        if kind:
            if 'rmTile' in m:raise ValueError('Map already present')
            m['recipe']=kind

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
