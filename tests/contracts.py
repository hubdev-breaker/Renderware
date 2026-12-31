"""Negative and edge case tests that need neither demo nor a Blender process."""
from pathlib import Path
import json,sys,copy,tempfile
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from contracts.manifest import validate
from compiler.pipeline import fingerprint
from compiler.lighting.seams import equalize,links
spec={'title':'Δ','source':'input.blend','views':[{'pose':[2,1,0,1,0],'label':'v'}]}
validate(spec)
validate(dict(spec,render={'reflectionWallY':-3.25}))
bad=[{'title':' '},{'source':None},{'views':[]},
     {'views':[{'label':'a','pose':[1,2,3,4,float('nan')]}]},
     {'views':[{'label':'a','pose':[1,2,3,4,5,-1,1,1]}]},
     {'navigation':{'bounds':[0,1,0,1,3,1]}},
     {'navigation':{'boxes':[[1,2,3,4,-1]]}},
     {'navigation':{'route':[[0]*6,[0]*6]}},
     {'portals':[{'group':[],'edge':[1,2]}]},
     {'render':{'reflectionPlane':False}},{'render':{'detail':-1}},
     {'render':{'reflectionPlane':float('inf')}},
     {'render':{'reflectionWallY':True}},{'render':{'reflectionWallY':float('nan')}},{'render':{'reflectionWallY':0,'reflectionPlane':0}},
     {'render':{'grain':'invalid'}}]
validate({**spec,'render':{'pigmentContrast':{'0':0.,'1':1}}})
bad.extend({'render':{'pigmentContrast':v}} for v in [
    {'00':1},{'-1':.1},{'256':.5},{'0':float('nan')},{'0':False},{'0':-1},{'0':1.01},[]])
bad.extend({'transport':v} for v in [
 {'grid':[1,25]},{'grid':[0,3]},{'grid':[2.5,3]},{'grid':[1,True]},
 {'ambient':[0,-1,0]},{'localProbe':[1,2]},{'height':1},{'unwrap':'no'}])
bad.extend({'render':{'triplanar':x}} for x in ([],{'-1':1},{'1':False},{'3':0},{'01':1},{'0':float('nan')},{'256':1}))
for patch in bad:
    try:validate({**spec,**patch})
    except ValueError:continue
    raise AssertionError(patch)
print('Rejected',len(bad),'malformed manifests')
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);p=d/'input.blend';p.write_bytes(b'v1')
    a=fingerprint(p,spec)
    assert a==fingerprint(p,dict(spec,views=[],navigation={},render={'detail':1}))
    assert a!=fingerprint(p,dict(spec,transport={'grid':[2,2]}))
    p.write_bytes(b'v2');assert a!=fingerprint(p,spec)
    # Equal geometry at a UV cut, with matched or different normals/materials.
    mesh=np.zeros((6,14),'<f4')
    mesh[:,:2]=[[0,0],[1,0],[0,1],[1,0],[0,0],[1,-1]]
    mesh[:,5]=1
    mesh[:,6:8]=(np.array([[2,3],[5,3],[2,5],[12,11],[9,11],[12,9]])+.5)/16
    np.arange(6,dtype='<u4').tofile(d/'index')
    np.ones(2,'u1').tofile(d/'casters')
    mesh.tofile(d/'mesh')
    pairs=links(d,16);assert len(pairs)==4,pairs
    value=np.zeros((16,16,3),'f');value[11]=1
    equalize(value,pairs)
    assert np.all(value[3,2:6]==.5) and np.all(value[11,9:13]==.5)
    for col in (5,13):
        other=mesh.copy();other[3:,col]+=1
        other.tofile(d/'mesh');assert not len(links(d,16))
    mesh.tofile(d/'mesh');np.array([1,3],'u1').tofile(d/'casters')
    assert not len(links(d,16))
print('PASS: cache identity, smooth cuts, split normals, separate materials and separate UV pages')

from compiler.materials.detail import surface_detail
assert surface_detail([0,.63,.33,0])==[0,.63,.33,0]
for bad_value in ([4,1,1],[1200,0,1,1],[0,0,2,0],[False,1,1,1],[0,1,float('nan'),0],None):
    try:surface_detail(bad_value)
    except ValueError:continue
    raise AssertionError(bad_value)
print('PASS: surface detail inputs')

from compiler.lighting.receivers import reflectance_map,texels
from compiler.lighting.reconstruct import reconstruct
from compiler.materials.layers import adjust_pigment
from PIL import Image
with tempfile.TemporaryDirectory() as directory:
    out=Path(directory)
    path=out/'layer0.png'
    Image.frombytes('RGB',(128,128),bytes([0,0,0,255,255,255])*8192).save(path)
    original=path.read_bytes()
    for srgb,gamma in [(True,1),(False,2.2),(False,1)]:
        np.testing.assert_allclose(reflectance_map(path,srgb,gamma),.5)
    m=dict(gain=.8,offset=.4,tile=0)
    adjust_pigment(out,[m],{'0':.25})
    assert abs(m['gain']-.2)<1e-6 and abs(m['offset']-.7)<1e-6 and path.read_bytes()==original
    for slot,material in [('0',dict(m,srgb=True)),('1',m),('0',dict(m,principled={}))]:
        try:adjust_pigment(out,[material],{slot:.12})
        except ValueError:pass
        else:raise AssertionError('Invalid pigment binding')
a=np.zeros((4,14),'f')
a[:,:3]=np.array([1.81,-.68,.22])-[.27,.49,.71]
a[:3,3:6]=np.eye(3)
a[3,3:6]=1
a[:,8:10]=[.8,.7]
tex=np.repeat(np.arange(16).reshape(4,4,1),3,axis=-1)
np.testing.assert_allclose(texels(tex,a,1)[:,0],[2,0,8,10/3],rtol=1e-6)
np.testing.assert_allclose(texels(tex,a)[:,0],7)
field=np.full((2048,48,3),117,dtype='u1')
field[:,20]=63
field[:,23:]=146
filtered=reconstruct(field,32)
assert np.array_equal(filtered,field)
print('PASS: linear GI, mirror projection, pigment, one-texel contact preservation')
