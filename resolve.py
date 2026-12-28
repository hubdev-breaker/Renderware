"""Resolve the Cycles film, then apply the scene's own display transform once."""
import bpy as B, numpy as np, os, ctypes as C
from pathlib import Path
root=Path('out').resolve()
lib=C.CDLL(str(root/'resolve.so'));lib.resolve.restype=None
lib.resolve.argtypes=[C.c_int,C.c_int]+[C.c_void_p]*7
s=B.context.scene
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
for name in os.getenv('VIEWS','room hall chair handle threshold window bedroom bed').split():
    layers=[]
    for key in ('Image','DiffCol','DiffDir','DiffInd','Emit','Normal','Depth'):
        path=next((root/'passes'/name).glob(key+'*.exr'))
        im=B.data.images.load(str(path),check_existing=False)
        im.colorspace_settings.name='Non-Color'
        w,h=im.size
        pixels=np.empty((h,w,4),'f')
        im.pixels.foreach_get(pixels.ravel())
        layers.append(pixels[:,:,:3].copy())
        B.data.images.remove(im)
    lib.resolve(w,h,*[a.ctypes.data for a in layers])
    assert np.isfinite(layers[0]).all()
    result=B.data.images.new(name,width=w,height=h,float_buffer=True)
    pixels[:,:,:3]=layers[0];pixels[:,:,3]=1.
    result.pixels.foreach_set(pixels.ravel())
    result.save_render(str(root/(name+'-cycles.png')),scene=s)
    B.data.images.remove(result)
    print('Resolved',name,w,h,flush=True)
