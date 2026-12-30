"""Isolate the shipped cube sampler on a known angular signal in Mesa GLES.
Run with paths to the previous and current standalone HTML (same scene).
"""
import os,sys,json
from pathlib import Path
os.environ['SIZE']='2048x5'
source=Path(__file__).with_name('render.py').read_text()
exec(source.split('prog=link(')[0])
gl.glDisable(3024)
gl.glViewport(0,0,W,H)
gl.glPixelStorei(3317,1)
gl.glPixelStorei(3333,1)
gl.glBindVertexArray(0)
vertex='''#version 300 es
void main(){
  gl_Position=vec4(vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2))*2.-1.,0.,1.);
}'''
def signal(d):
    x,y,z=(d/np.linalg.norm(d,axis=-1,keepdims=True)).transpose(2,0,1)
    return .03+.74*np.maximum(0,x*y*2)**8*(.5+.5*np.cos(89*np.arctan2(y,x)+17*z))
def sample(shader,side,negative):
    frag='''#version 300 es
#define RW_HYBRID
precision highp float;
precision highp int;
uniform highp sampler2DArray captures;
out vec4 color;
'''+shader+'''
void main(){
  float angle=0.7853981634+(gl_FragCoord.x/2048.-.5)*1.45;
  vec3 d=normalize(vec3(cos(angle),sin(angle),.3*(gl_FragCoord.y-2.5)));
  color=vec4(sampleLive(d,24,.04,vec3('''+('1.' if negative else '0.')+''')),1.);
}'''
    prog=link(frag,vertex)
    gl.glUseProgram(prog)
    gl.glUniform1i(gl.glGetUniformLocation(prog,b'captures'),0)
    h=c_uint();gl.glGenTextures(1,byref(h));gl.glBindTexture(35866,h)
    x,y=np.meshgrid((np.arange(side)+.5)*2/side-1,(np.arange(side)+.5)*2/side-1)
    z=np.ones_like(x)
    planes=[(z,-x,y),(-z,x,y),(x,z,y),(-x,-z,y),(x,-y,z),(x,y,-z)]
    values=np.stack([signal(np.stack(v,axis=2)) for v in planes])
    encoded=np.log2(1+16*values)/np.log2(1025) if 'log2(1025.' in shader else np.sqrt(values/64)
    data=np.rint(128+(-127 if negative else 127)*encoded).astype('u1')
    gl.glTexImage3D(35866,0,33321,side,side,6,0,6403,5121,data.tobytes())
    for prop,v in [(10241,9987),(10242,33071),(10243,33071)]:gl.glTexParameteri(35866,prop,v)
    gl.glGenerateMipmap(35866)
    gl.glDrawArrays(4,0,3)
    raw=create_string_buffer(W*H*4)
    gl.glReadPixels(0,0,W,H,6408,5121,raw)
    assert gl.glGetError()==0
    gl.glDeleteProgram(prog);gl.glDeleteTextures(1,byref(h))
    return np.frombuffer(raw.raw,'u1').reshape(H,W,4)[:,:,0]/255.
a,z=np.meshgrid(np.pi/4+((np.arange(W)+.5)/W-.5)*1.45,.3*(np.arange(H)-2))
target=signal(np.stack((np.cos(a),np.sin(a),z),axis=2))
assert target.std()>.1
scores={}
for i,path in enumerate(sys.argv[1:3]):
    v=json.JSONDecoder().raw_decode(Path(path).read_text().split('const assets=',1)[1])[0]
    s=v['fs']['medium']
    sampler=s[s.index('vec3 faceLight(') if 'vec3 faceLight(' in s else s.rindex('vec3 sampleLive('):s.rindex('vec3 fieldSample(')]
    for size in (64,96,128):
        for negative in (False,True):
            rgb=sample(sampler,size,negative)
            if negative:rgb=1-rgb
            err=float(np.abs(rgb-target).mean())
            seam=float(np.abs(rgb[:,W//2-1]-rgb[:,W//2]).mean())
            key=str(size)+('-' if negative else '+')
            scores.setdefault(key,[]).append(dict(mae=round(err,7),seam=round(seam,7)))
print(json.dumps(scores,indent=2))
if len(sys.argv)>2:
    for old,new in scores.values():
        assert new['mae']<old['mae'] and new['seam']<.025
