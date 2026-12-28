"""Render runtime shaders on Mesa GLES 3 with no display or browser."""
from ctypes import *
from shader import compile_shader,profiles,local_shader,texture_files
from pathlib import Path
from math import sin,cos
from PIL import Image
import numpy as np,os,json
trial=os.getenv("TRIAL")
adaptive=trial in ('atlas','both') or os.getenv('ADAPTIVE')=='1'
dense=trial in ('dense','atlas')
profile=os.getenv("PROFILE","maximum")
light=profiles[profile]["atlas"]==2048
suffix="-2k" if light else ""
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
def link(fragment):
    prog=gl.glCreateProgram()
    for file,kind in [('room.vert',35633),('room.frag',35632)]:
        s=gl.glCreateShader(kind)
        gl.glShaderSource(s,1,byref(c_char_p(fragment.encode() if file=='room.frag' else Path(file).read_bytes())),None)
        gl.glCompileShader(s);msg=create_string_buffer(8192)
        gl.glGetShaderInfoLog(s,8192,None,msg)
        if msg.value:print(msg.value)
        ok=c_int();gl.glGetShaderiv(s,35713,byref(ok));assert ok.value, msg.value
        gl.glAttachShader(prog,s)
    gl.glLinkProgram(prog);gl.glGetProgramiv(prog,35714,byref(ok));assert ok.value
    return prog
prog=link(compile_shader(profile,dense=dense,adaptive=adaptive))
special=link(local_shader())
gl.glUseProgram(prog)
gl.glPixelStorei(3317,1)
def uniform(k):return gl.glGetUniformLocation(prog,k.encode())
buffers=json.loads(Path('out/buffers.json').read_text())
vertex=c_uint();element=c_uint()
gl.glGenBuffers(1,byref(vertex));gl.glGenBuffers(1,byref(element))
for target,buf,file in [(34962,vertex,'vertices.bin'),(34963,element,'elements.bin')]:
    gl.glBindBuffer(target,buf)
    data=Path('out/'+file).read_bytes()
    gl.glBufferData(target,len(data),data,35044)
pages={}
for base in set(d[7] for d in buffers['draws']):
    vao=c_uint();gl.glGenVertexArrays(1,byref(vao));gl.glBindVertexArray(vao)
    pages[base]=vao
    gl.glBindBuffer(34963,element)
    for i,(m,offset) in enumerate([(3,0),(3,12),(2,24),(2,32),(4,40)]):
        gl.glEnableVertexAttribArray(i);gl.glVertexAttribPointer(i,m,5121 if i==4 else 5126,0,44,ptr(base*44+offset))
for i,(target,name) in enumerate([(3553,'light'),(35866,'grain')]):
    gl.glActiveTexture(33984+i);t=c_uint();gl.glGenTextures(1,byref(t));gl.glBindTexture(target,t)
    gl.glUniform1i(uniform(name),i)
    if i:
        images=b''.join(Image.open('out/'+file).convert('RGB').tobytes() for file in texture_files())
        gl.glTexImage3D(target,0,32849,1024,1024,len(texture_files()),0,6407,5121,images)
        gl.glGenerateMipmap(target)
    else:
        image=Image.open('out/light'+suffix+'.png')
        gl.glTexImage2D(target,0,32849,*image.size,0,6407,5121,image.tobytes())
    gl.glTexParameteri(target,10241,9987 if i else 9729)
gl.glActiveTexture(33986);t=c_uint();gl.glGenTextures(1,byref(t));gl.glBindTexture(3553,t)
gl.glUniform1i(uniform('viewLut'),2)
gl.glTexImage2D(3553,0,32849,2304,48,0,6407,5121,Image.open('out/view.png').convert('RGB').tobytes())
gl.glTexParameteri(3553,10241,9729);gl.glTexParameteri(3553,10242,33071)
field='radiance.png' if adaptive else 'trial-'+trial+'.png' if trial in ('half','adaptive') else 'field.png'
visibility=('sun' if dense else 'visibility')+suffix+'.png'
for i,key,file in [(3,'environmentMap',field),(4,'sunVisibility',visibility),(5,'distances','distance.png')]:
    target=32879 if i==5 else 3553
    gl.glActiveTexture(33984+i);t=c_uint();gl.glGenTextures(1,byref(t));gl.glBindTexture(target,t)
    im=Image.open('out/'+file)
    gl.glUniform1i(uniform(key),i)
    if i==5:
        pack=json.loads(Path('out/volume.json').read_text())['pack']
        X,Y,Z=json.loads(Path('out/volume.json').read_text())['dim']
        # Exercise the same R8-to-volume copies as WebGL 2.
        stage=c_uint();fb=c_uint()
        gl.glGenTextures(1,byref(stage));gl.glBindTexture(3553,stage)
        gl.glTexImage2D(3553,0,33321,*im.size,0,6403,5121,im.tobytes())
        gl.glGenFramebuffers(1,byref(fb));gl.glBindFramebuffer(36160,fb)
        gl.glFramebufferTexture2D(36160,36064,3553,stage,0)
        assert gl.glCheckFramebufferStatus(36160)==36053
        gl.glTexStorage3D(target,1,33321,X,Y,Z)
        for k in range(Z):gl.glCopyTexSubImage3D(target,0,0,0,k,(k%pack)*X,(k//pack)*Y,X,Y)
        gl.glBindFramebuffer(36160,0);gl.glDeleteFramebuffers(1,byref(fb));gl.glDeleteTextures(1,byref(stage))
        assert gl.glGetError()==0
        gl.glTexParameteri(target,32882,33071)
    else:gl.glTexImage2D(target,0,32849 if i==3 else 33321,*im.size,0,6407 if i==3 else 6403,5121,im.tobytes())
    for prop,value in [(10241,9729),(10242,33071),(10243,33071)]:gl.glTexParameteri(target,prop,value)
gl.glActiveTexture(33990);t=c_uint();gl.glGenTextures(1,byref(t));gl.glBindTexture(3553,t)
im=Image.open('out/local.png')
gl.glTexImage2D(3553,0,32849,*im.size,0,6407,5121,im.tobytes())
for prop,value in [(10241,9729),(10242,33071),(10243,33071)]:gl.glTexParameteri(3553,prop,value)
gl.glEnable(2929);gl.glViewport(0,0,W,H)
draws=buffers['draws']
def view(name,x,y,z,a,b,*optics):
    F,cx,cy=optics or (916.48,768,512)
    gl.glUniform2f(uniform('scale'),c_float(F/768),c_float(F/512))
    gl.glUniform2f(uniform('shift'),c_float(cx/768-1),c_float(1-cy/512))
    gl.glClearColor(c_float(1),c_float(0),c_float(1),c_float(1))
    gl.glClear(16640)
    for key,vec in [('eye',(x,y,z)),('R',(cos(a),-sin(a),0)),('U',(-sin(a)*sin(b),-cos(a)*sin(b),cos(b))),('F',(sin(a)*cos(b),cos(a)*cos(b),sin(b)))]:
        gl.glUniform3fv(uniform(key),1,(c_float*3)(*vec))
    tx=(max(768,512*W/H)+abs(cx-768))/F
    ty=(512+abs(cy-512))/F
    switched=False
    for offset,count,X,Y,Z,r,gate,base in draws:
        if not os.getenv('NO_CULL'):
            if isinstance(gate,list) and y<gate[1] and (x-gate[0])*gate[2]<gate[3]*(gate[1]-y):continue
            dx,dy,dz=X-x,Y-y,Z-z
            along=sin(a)*dx+cos(a)*dy
            depth=cos(b)*along+sin(b)*dz
            if depth+r<.03:continue
            if abs(cos(a)*dx-sin(a)*dy)>max(0,depth)*tx+r*(1+tx*tx)**.5:continue
            if abs(cos(b)*dz-sin(b)*along)>max(0,depth)*ty+r*(1+ty*ty)**.5:continue
        if gate=='local' and not switched:
            switched=True
            gl.glUseProgram(special)
            for key in ('eye','R','U','F','scale','shift','diffuseOnly','noField','grain','viewLut'):
                loc=gl.glGetUniformLocation(special,key.encode())
                if key in ('diffuseOnly','noField','grain','viewLut'):
                    val=c_int()
                    gl.glGetUniformiv(prog,uniform(key),byref(val))
                    gl.glUniform1i(loc,val)
                else:
                    val=(c_float*3)()
                    gl.glGetUniformfv(prog,uniform(key),val)
                    (gl.glUniform2fv if key in ('scale','shift') else gl.glUniform3fv)(loc,1,val)
            gl.glUniform1i(gl.glGetUniformLocation(special,b'localMap'),6)
            gl.glUniform1i(gl.glGetUniformLocation(special,b'component'),int(os.getenv('COMPONENT',0)))
        gl.glBindVertexArray(pages[base])
        gl.glDrawElements(4,count,5123 if buffers['indexSize']==2 else 5125,ptr(offset))
    if switched:gl.glUseProgram(prog)
    pixels=create_string_buffer(W*H*4)
    gl.glReadPixels(0,0,W,H,6408,5121,pixels)
    assert not gl.glGetError()
    img=Image.frombytes('RGBA',(W,H),pixels.raw).convert('RGB').transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    holes=np.all(np.asarray(img)==[255,0,255],axis=-1).sum()
    if holes:print(name,'uncovered',holes)
    if name.startswith('scan'):return holes
    assert holes==0, name
    if name=="motion":return np.array(img,dtype="f")
    if profile!='maximum':name+='-'+profile
    if not name.endswith(('-diffuse','-noField')):img.save('out/'+name+'.jpg',quality=95)
    img.save('out/'+name+'-web.png')
import json,sys
views=json.loads(Path('views.json').read_text())
if trial:
    (Path('out')/profile/trial).mkdir(parents=True,exist_ok=True)
    views.update(json.loads(Path('holdout.json').read_text()))
    for name,pose in views.items():
        raw=view("motion",*pose)
        Image.fromarray(raw.astype('u1')).save(Path('out')/profile/trial/(name+'.png'),compress_level=1)
    sys.exit(0)
scan_only='--stability' in sys.argv
for name,pose in views.items():
    if len(sys.argv)==1 or name in sys.argv[1:]:view(name,*pose)
if not scan_only:
    if len(sys.argv)>1:sys.exit(0)
    gl.glUniform1i(uniform('noField'),1)
    for name,pose in views.items():
        if name in ('room','hall','chair','handle','threshold','window','bedroom','bed','objects','glass'):view(name+'-noField',*pose)
    gl.glUniform1i(uniform('noField'),0)
    gl.glUniform1i(uniform('diffuseOnly'),1)
    for name,pose in json.loads(Path('views.json').read_text()).items():view(name+'-diffuse',*pose)
    gl.glUniform1i(uniform('diffuseOnly'),0)
W,H=240,160
gl.glViewport(0,0,W,H)
holes=0
poses=[(0,.15),(-.5,2.14),(.65,4.63),(-.63,6.5),(0,7.52),(.07,8.34),(-1.6,9.4),(1.62,11.35),(-1.51,13.18),(.47,13.51),(1.55,14.4),(1.55,15.66),(-1.71,16.72),(.01,15.2),(1.89,18.38)]
for index,(x,y) in enumerate(poses):
    for j in range(8):
        for b in [-1.24,-.42,.42,1.24]:
            holes+=view('scan %d %d %.2f'%(index,j,b),x,y,1.45,j*np.pi/4,b)
print('480 angles, uncovered pixels',holes)
assert holes==0

# Return to exactly the same poses after moving through the portal. Detect history,
# time-dependent film grain, missing pixels and reproducibility regressions.
samples=[(.06,6.45+.087*i,1.45,-.018*i,-.07) for i in range(36)]
samples.extend([(1.56,13.05+.086*i,1.45,-.014*i,-.14) for i in range(36)])
frames=[view('motion',*pose) for pose in samples]
assert all(np.array_equal(view('motion',*pose),ref) for pose,ref in zip(samples[::-1],frames[::-1]))
# At fixed eye position changing only the sensor shift must reproduce the
# overlapping image. Integer, even pitch preserves derivative quads.
offset=32
reproj=[]
for x,y,z,a,b,*_ in views.values():
    q=view('motion',x,y,z,a,b)
    r=view('motion',x,y,z,a,b,916.48,768+1536*offset/W,512)
    reproj.append(float(np.abs(q[:,:-offset]-r[:,offset:]).mean()))
assert max(reproj)<.25
results=dict(uncovered_480= int(holes),round_trip_exact=len(samples),overlap_shift_mae=reproj)
Path('out/stability-'+('adaptive-' if adaptive else '')+profile+'.json').write_text(json.dumps(results,indent=2))
print('Identical round trip',len(frames),'worst overlap MAE',max(reproj))
