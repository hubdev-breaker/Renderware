"""Encode linear Cycles layers, HDR panorama and geometric transmission field."""
from pathlib import Path
from PIL import Image
import numpy as np,json
from scipy.ndimage import distance_transform_edt,gaussian_filter,median_filter
out=Path('out')
def encode(x):
    assert np.isfinite(x).all()
    return np.clip(np.log2(1+np.maximum(0,x)*32)*32+.5,0,255).astype('u1')
layers=[]
for key in ['DIRECT','INDIRECT']:
    raw=np.load(out/('local-'+key+'.npy'))
    # Small support inside the four-texel guards. Preserve direct shadow boundaries.
    lum=np.log1p(np.maximum(raw,0)*32)
    robust=median_filter(lum,(3,3,1))
    soft=gaussian_filter(robust,(1.6 if key=='DIRECT' else 2.,)*2+(0,))
    delta=np.max(abs(soft-robust),axis=2,keepdims=True)
    blur=soft+(robust-soft)*np.clip((delta-.22)*2,0,1)
    layers.append(encode(np.expm1(blur)/32))
sky=gaussian_filter(np.load(out/'glossy.npy'),(.8,.8,0),mode=('nearest','wrap','nearest'))
exit_field=np.load(out/'exit-field.npy')
valid=exit_field[:,:,0]>0
stats=json.loads((out/'thickness.json').read_text())
if not valid.any():
    if any(r.get('principled',{}).get('transmission',0) for r in json.loads((out/'local.json').read_text())):
        raise ValueError('No measured transmission paths')
    page=np.zeros((512,1024,3),'u1')
    page[:,:512]=encode(np.load(out/'ggx.npy'))
    (out/'page.json').write_text(json.dumps(dict(offset=0)))
    Image.fromarray(np.vstack([*layers,encode(sky),page])).save(out/'local.png')
    raise SystemExit(0)
d,nearest=distance_transform_edt(~valid,return_indices=True)
exit_field=exit_field[tuple(nearest)]
mm=exit_field[:,:,0]*1000
code=np.clip(np.round(255*np.sqrt(mm/200)),0,255)
decoded=200*(code/255)**2
stats['quantization_mae_mm']=float(np.abs(decoded-mm)[valid].mean())
stats['max_error_mm']=float(np.abs(decoded-mm)[valid].max())
(out/'thickness.json').write_text(json.dumps(stats,indent=2))
# Octahedral unit normal in GB. Empty blocks outside the guard compress to zero.
n=gaussian_filter(exit_field[:,:,1:],(.75,.85,0));n/=np.abs(n).sum(axis=-1,keepdims=True)
v=n[:,:,:2]
octa=np.where(n[:,:,2:]>=0,v,(1-abs(v[:,:,::-1]))*np.where(v<0,-1,1))
data=np.dstack([code,np.round((octa+1)*127.5)]).astype('u1')
data[d>3]=0
x0=max(0,int(np.where(valid)[1].min())-4)
assert np.where(valid)[1].max()-x0<508, 'transmission charts exceed half-page'
page=np.zeros_like(data)
page[:,:512]=encode(np.load(out/'ggx.npy'))
page[:,512:]=np.pad(data,((0,0),(0,512),(0,0)))[ :,x0:x0+512]
(out/'page.json').write_text(json.dumps(dict(offset=(512-x0)/1024)))
Image.fromarray(np.vstack([*layers,encode(sky),page])).save(out/'local.png')
