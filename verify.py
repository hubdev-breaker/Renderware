"""Render runtime shaders on Mesa GLES 3 with no display or browser."""
from ctypes import *
from pathlib import Path
from math import sin,cos
from PIL import Image
import numpy as np,os
os.environ['EGL_PLATFORM']='surfaceless'
egl=CDLL('libEGL.so.1'); gl=CDLL('libGLESv2.so.2')
ptr=c_void_p
def obj(f,*args):
    f.restype=ptr
    return ptr(f(*args))
def attr(*a):return (c_int*(len(a)+1))(*a,0x3038)
d=obj(egl.eglGetDisplay,0)
assert egl.eglInitialize(d,None,None)
cfg=ptr();count=c_int()
assert egl.eglChooseConfig(d,attr(0x3033,1,0x3040,64,0x3025,24,0x3024,8,0x3023,8,0x3022,8),byref(cfg),1,byref(count)) and count.value
W,H=1080,720
surf=obj(egl.eglCreatePbufferSurface,d,cfg,attr(0x3057,W,0x3056,H))
ctx=obj(egl.eglCreateContext,d,cfg,None,attr(0x3098,3))
assert egl.eglMakeCurrent(d,surf,surf,ctx)
prog=gl.glCreateProgram()
for file,kind in [('room.vert',35633),('room.frag',35632)]:
    s=gl.glCreateShader(kind)
    gl.glShaderSource(s,1,byref(c_char_p(Path(file).read_bytes())),None)
    gl.glCompileShader(s);msg=create_string_buffer(8192)
    gl.glGetShaderInfoLog(s,8192,None,msg)
    if msg.value:print(msg.value)
    gl.glAttachShader(prog,s)
gl.glLinkProgram(prog);gl.glUseProgram(prog)
def uniform(k):return gl.glGetUniformLocation(prog,k.encode())
for i,(target,name) in enumerate([(34962,'mesh'),(34963,'index')]):
    buf=c_uint();gl.glGenBuffers(1,byref(buf));gl.glBindBuffer(target,buf)
    data=Path('out/'+name).read_bytes()
    gl.glBufferData(target,len(data),data,35044)
for i,(m,offset) in enumerate([(3,0),(3,12),(2,24),(2,32),(4,40)]):
    gl.glEnableVertexAttribArray(i);gl.glVertexAttribPointer(i,m,5126,0,56,ptr(offset))
for i,(target,name) in enumerate([(3553,'light'),(35866,'grain')]):
    gl.glActiveTexture(33984+i);t=c_uint();gl.glGenTextures(1,byref(t));gl.glBindTexture(target,t)
    gl.glUniform1i(uniform(name),i)
    if i:
        images=b''.join(Image.open('out/t%d.jpg'%j).convert('RGB').tobytes() for j in range(7))
        gl.glTexImage3D(target,0,32849,1024,1024,7,0,6407,5121,images)
        gl.glGenerateMipmap(target)
    else:gl.glTexImage2D(target,0,32849,4096,4096,0,6407,5121,Image.open('out/light.png').tobytes())
    gl.glTexParameteri(target,10241,9987 if i else 9729)
gl.glActiveTexture(33986);t=c_uint();gl.glGenTextures(1,byref(t));gl.glBindTexture(3553,t)
gl.glUniform1i(uniform('viewLut'),2)
gl.glTexImage2D(3553,0,32849,2304,48,0,6407,5121,Image.open('out/view.png').convert('RGB').tobytes())
gl.glTexParameteri(3553,10241,9729);gl.glTexParameteri(3553,10242,33071)
gl.glEnable(2929);gl.glViewport(0,0,W,H)
def view(name,x,y,z,a,b,*optics):
    F,cx,cy=optics or (916.48,768,512)
    gl.glUniform2f(uniform('scale'),c_float(F/768),c_float(F/512))
    gl.glUniform2f(uniform('shift'),c_float(cx/768-1),c_float(1-cy/512))
    gl.glClearColor(c_float(1),c_float(0),c_float(1),c_float(1))
    gl.glClear(16640)
    for key,vec in [('eye',(x,y,z)),('R',(cos(a),-sin(a),0)),('U',(-sin(a)*sin(b),-cos(a)*sin(b),cos(b))),('F',(sin(a)*cos(b),cos(a)*cos(b),sin(b)))]:
        gl.glUniform3fv(uniform(key),1,(c_float*3)(*vec))
    gl.glDrawElements(4,len(data)//4,5125,None)
    pixels=create_string_buffer(W*H*4)
    gl.glReadPixels(0,0,W,H,6408,5121,pixels)
    assert not gl.glGetError()
    img=Image.frombytes('RGBA',(W,H),pixels.raw).convert('RGB').transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    holes=np.all(np.asarray(img)==[255,0,255],axis=-1).sum()
    if holes:print(name,'uncovered',holes)
    if name.startswith('scan'):return holes
    assert holes==0, name
    if not name.endswith('-diffuse'):img.save('out/'+name+'.jpg',quality=95)
    img.save('out/'+name+'-web.png')
import json,sys
views=json.loads(Path('views.json').read_text())
for name,pose in views.items():
    if len(sys.argv)==1 or name in sys.argv[1:]:view(name,*pose)
if len(sys.argv)>1:sys.exit(0)
gl.glUniform1i(uniform('diffuseOnly'),1)
for name,pose in json.loads(Path('views.json').read_text()).items():view(name+'-diffuse',*pose)
gl.glUniform1i(uniform('diffuseOnly'),0)
W,H=240,160
gl.glViewport(0,0,W,H)
holes=0
poses=[(0,.15),(-.5,2.14),(.65,4.63),(-.63,6.5),(0,7.52),(.07,8.34),(-1.6,9.4),(1.62,11.35),(-1.51,13.18),(.47,13.51)]
for index,(x,y) in enumerate(poses):
    for j in range(8):
        for b in [-1.24,-.42,.42,1.24]:
            holes+=view('scan %d %d %.2f'%(index,j,b),x,y,1.45,j*np.pi/4,b)
print('320 angles, uncovered pixels',holes)
assert holes==0
