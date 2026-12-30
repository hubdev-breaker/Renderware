import numpy as np
import base64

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
