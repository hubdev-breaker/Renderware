"""Render runtime shaders on Mesa GLES 3 with no display or browser."""
from ctypes import *
import sys,io,base64
from pathlib import Path
from math import sin,cos
from PIL import Image
import numpy as np,os,json

html=Path(sys.argv[1]).read_text()
buffers=json.JSONDecoder().raw_decode(html.split('const assets=',1)[1])[0]
def img(key):return Image.open(io.BytesIO(base64.b64decode(key.split(',')[1])))
profile=os.getenv('PROFILE','medium')
light=buffers['profiles'][profile]['small']
adaptive=int(os.getenv('ADAPTIVE',0))
dense=not int(os.getenv('COMPACT',0))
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
samples=int(os.getenv('MSAA',0))
assert egl.eglChooseConfig(d,attr(0x3033,1,0x3040,64,0x3025,24,0x3024,8,0x3023,8,0x3022,8),byref(cfg),1,byref(count)) and count.value
W,H=map(int,os.getenv('SIZE','900x600').split('x'))
surf=obj(egl.eglCreatePbufferSurface,d,cfg,attr(0x3057,W,0x3056,H))
ctx=obj(egl.eglCreateContext,d,cfg,None,attr(0x3098,3))
assert egl.eglMakeCurrent(d,surf,surf,ctx)
def link(fragment,vertex_code=None):
    if os.getenv('HYBRID'):fragment=fragment.replace('\n','\n#define RW_HYBRID\n',1)
    prog=gl.glCreateProgram()
    for file,kind in [('geometry.vert',35633),('surface.frag',35632)]:
        s=gl.glCreateShader(kind)
        gl.glShaderSource(s,1,byref(c_char_p(fragment.encode() if file=='surface.frag' else (vertex_code or buffers['vs']).encode())),None)
        gl.glCompileShader(s);msg=create_string_buffer(8192)
        gl.glGetShaderInfoLog(s,8192,None,msg)
        if msg.value:print(msg.value)
        ok=c_int();gl.glGetShaderiv(s,35713,byref(ok));assert ok.value, msg.value
        gl.glAttachShader(prog,s)
    gl.glLinkProgram(prog);gl.glGetProgramiv(prog,35714,byref(ok));assert ok.value
    return prog
prog=link(buffers[('adaptiveFS' if dense else 'combinedFS') if adaptive else ('fs' if dense else 'compactFS')][profile])
special=link(buffers['localFS']) if buffers['localFS'] else None
gl.glUseProgram(prog)
gl.glPixelStorei(3317,1)
def uniform(k):return gl.glGetUniformLocation(prog,k.encode())

vertex=c_uint();element=c_uint()
gl.glGenBuffers(1,byref(vertex));gl.glGenBuffers(1,byref(element))
for target,buf,file in [(34962,vertex,'mesh'),(34963,element,'index')]:
    gl.glBindBuffer(target,buf)
    data=base64.b64decode(buffers[file])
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
        images=b''.join(img(file).convert('RGB').tobytes() for file in buffers['tiles'])
        gl.glTexImage3D(target,0,32849,buffers['side'],buffers['side'],len(buffers['tiles']),0,6407,5121,images)
        gl.glGenerateMipmap(target)
    else:
        image=img(buffers['mapSmall' if light else 'map'])
        gl.glTexImage2D(target,0,32849,*image.size,0,6407,5121,image.tobytes())
    gl.glTexParameteri(target,10241,9987 if i else 9729)
if 'surfaceData' in buffers:
    for x,y,w,h,pixels in buffers['patches']['mapSmall' if light else 'map']:
        gl.glActiveTexture(33984)
        gl.glTexSubImage2D(3553,0,x,y,w,h,6407,5121,base64.b64decode(pixels))
    gl.glActiveTexture(33992);t=c_uint();gl.glGenTextures(1,byref(t));gl.glBindTexture(35866,t)
    gl.glTexImage3D(35866,0,32856,256,256,4,0,6408,5121,base64.b64decode(buffers['surfaceData']))
    gl.glGenerateMipmap(35866)
    gl.glUniform1i(uniform('finishMap'),8);gl.glUniform1i(uniform('captures'),8)
    gl.glUniform1f(uniform('curve'),c_float(buffers['lighting'].get('curve',1)))
gl.glActiveTexture(33986);t=c_uint();gl.glGenTextures(1,byref(t));gl.glBindTexture(3553,t)
gl.glUniform1i(uniform('viewLut'),2)
gl.glTexImage2D(3553,0,32849,2304,48,0,6407,5121,img(buffers['lut']).convert('RGB').tobytes())
gl.glTexParameteri(3553,10241,9729);gl.glTexParameteri(3553,10242,33071)
field='radiance' if adaptive else 'field'
visibility=('sunSmall' if light else 'sun') if dense else ('compactSmall' if light else 'compactSun')
for i,key,file in [(3,'environmentMap',field),(4,'sunVisibility',visibility),(5,'distances','distance')]:
    target=32879 if i==5 else 3553
    gl.glActiveTexture(33984+i);t=c_uint();gl.glGenTextures(1,byref(t));gl.glBindTexture(target,t)
    im=img(buffers[file])
    gl.glUniform1i(uniform(key),i)
    if i==5:
        pack=buffers['pack']
        X,Y,Z=buffers['grid']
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
im=img(buffers['localMap']) if special else Image.new('RGB',(1,1))
gl.glTexImage2D(3553,0,32849,*im.size,0,6407,5121,im.tobytes())
for prop,value in [(10241,9729),(10242,33071),(10243,33071)]:gl.glTexParameteri(3553,prop,value)
gl.glEnable(2929);gl.glViewport(0,0,W,H)
draws=buffers['draws']
scan=int(os.getenv('SCAN',0))
target=int(os.getenv('EDIT_ID',-1))
offset3=np.fromstring(os.getenv('MOVE','0,0,0'),sep=',')
sizes=np.fromstring(os.getenv('SCALE','1,1,1'),sep=',')
angle=np.deg2rad(float(os.getenv('YAW',0)))
basis=np.array([[cos(angle),sin(angle),0],[-sin(angle),cos(angle),0],[0,0,1]])
lighting=buffers.get('lighting',{})
probes=lighting.get('probes',[])
probes=probes[:lighting.get('customCount',len(probes))]
rig=np.zeros((96,5,4),'<f4')
for i,q in enumerate(probes):
    radius=q.get('radius',max(1,np.linalg.norm(np.subtract(q['hi'],q['lo']))*.68))
    rig[i,:3]=[[*q['p'],radius],[*q['lo'],i],[*q['hi'],-1]]
num_edits=0
hybrid=os.getenv('HYBRID')
jobfile=hybrid or os.getenv('PREVIEW')
job={}
if jobfile:
    job=json.loads(Path(jobfile).read_text())
    target=job['idx'];offset3=np.broadcast_to(np.asarray(job['offset']), (3,)) if isinstance(job['offset'],list) else np.array([job['offset'],0,0])
    changes=job['lights'] if 'lights' in job else [{'q':job['q'],'sign':1}]
    for item in changes:
        if os.getenv('ONLY_GEOMETRY'):break
        q=item['q'];u,v,n=q['u'],q['v'],q['normal']
        power=[a*q.get('gain',1)*item['sign'] for a in q['radiance']]
        rig[24+num_edits]=[[*q['p'],4*np.linalg.norm(u)*np.linalg.norm(v)],[*n,max(np.linalg.norm(u),np.linalg.norm(v))],[*power,14],[*u,0],[*v,0]]
        num_edits+=1
sources=list(lighting.get('area',[]))
for change in job.get('lights',[]):
    q=change['q']
    if q['source']>=0:sources[q['source']]=q if change['sign']>0 else None
    elif change['sign']>0:sources.append(q)
sources=[q for q in sources if q]
for i,q in enumerate(sources):
    rig[72+i]=[[*q['p'],0],[*q['normal'],0],[*(v*q.get('gain',1) for v in q['radiance']),0],[*q['u'],0],[*q['v'],0]]
if hybrid:
    legacy=bool(os.getenv('LEGACY'))
    if not legacy:num_edits=0
    for unit,key,shape,fmt,channels in [(12,'patch','size',33323,33319),(13,'rgb','shape',32849 if legacy else 32856,6407 if legacy else 6408)]:
        if key not in job:continue
        gl.glActiveTexture(33984+unit);t=c_uint();gl.glGenTextures(1,byref(t));gl.glBindTexture(32879,t)
        linear=key=='rgb' and job.get('linear')
        gl.glTexImage3D(32879,0,34842 if linear else fmt,*job[shape],0,channels,5126 if linear else 5121,base64.b64decode(job[key]))
        for prop,value in [(10241,9729),(10242,33071),(10243,33071),(32882,33071)]:gl.glTexParameteri(32879,prop,value)
if 'EMITTER' in os.environ:
    u,v,n=np.array(json.loads(os.environ['EMITTER']))
    rig[24]=[[*json.loads(os.environ['LIGHT_POS']),4*np.linalg.norm(u)*np.linalg.norm(v)],
             [*n,max(np.linalg.norm(u),np.linalg.norm(v))],[24,17,10,14],[*u,0],[*v,0]]
    num_edits=1
gl.glActiveTexture(33993);rig_tex=c_uint();gl.glGenTextures(1,byref(rig_tex));gl.glBindTexture(3553,rig_tex)
gl.glTexImage2D(3553,0,34836,5,96,0,6408,5126,rig.tobytes())
for prop in [10241,10240]:gl.glTexParameteri(3553,prop,9728)
for program in [special,prog]:
    if not program:continue
    gl.glUseProgram(program)
    for key,value in [('rig',9),('sourceCount',len(sources)),('patchField',5),('bounceField',5),('liveCount',len(probes)),('focusID',int(os.getenv('FOCUS','0'))),
                      ('customField',int(os.getenv('CUSTOM',int('customCount' in lighting)))),
                      ('hasPlane',int('reflectionPlane' in buffers.get('render',{}) and profile!='light')),('editCount',num_edits),('scan',scan)]:
        gl.glUniform1i(gl.glGetUniformLocation(program,key.encode()),value)
    if hybrid:
        def location(k):return gl.glGetUniformLocation(program,k.encode())
        for key,value in [('patchField',12 if 'patch' in job else 5),('bounceField',13 if 'rgb' in job else 5),('hasPatch',int('patch' in job)),('hasBounce',int('rgb' in job))]:
            gl.glUniform1i(location(key),value)
        for key,data in [('patchLo',job.get('lo',[0]*3)),('patchSize',job.get('size',[0]*3))]:
            gl.glUniform3fv(location(key),1,(c_float*3)(*data))
        meta=buffers['occluders']
        gl.glUniform4fv(location('volumeInfo'),1,(c_float*4)(*meta['origin'],meta['cell']))
if scan:gl.glDisable(3024)
gl.glActiveTexture(33990)
if samples:
    single=c_uint()
    gl.glGenFramebuffers(1,byref(single))
    gl.glBindFramebuffer(0x8D40,single)
    color=c_uint()
    gl.glGenRenderbuffers(1,byref(color))
    gl.glBindRenderbuffer(0x8D41,color)
    gl.glRenderbufferStorage(0x8D41,0x8058,W,H)
    gl.glFramebufferRenderbuffer(0x8D40,0x8CE0,0x8D41,color)
    assert gl.glCheckFramebufferStatus(0x8D40)==0x8CD5
    multi=c_uint()
    gl.glGenFramebuffers(1,byref(multi))
    gl.glBindFramebuffer(0x8D40,multi)
    for attachment,fmt in [(0x8CE0,0x8058),(0x8D00,0x81A6)]:
        rb=c_uint()
        gl.glGenRenderbuffers(1,byref(rb))
        gl.glBindRenderbuffer(0x8D41,rb)
        gl.glRenderbufferStorageMultisample(0x8D41,samples,fmt,W,H)
        gl.glFramebufferRenderbuffer(0x8D40,attachment,0x8D41,rb)
    assert gl.glCheckFramebufferStatus(0x8D40)==0x8CD5
    actual=c_int()
    gl.glGetIntegerv(0x80A9,byref(actual))
    assert actual.value==samples
plane=buffers.get('render',{}).get('reflectionPlane')
enabled=plane is not None and profile!='light' and not os.getenv('NO_REFLECTION')
if enabled:
    ratio=min(.75 if profile=='maximum' else .5,1024/max(W,H))
    mw,mh=max(1,int(W*ratio)),max(1,int(H*ratio))
    mirror=c_uint();tex=c_uint();dep=c_uint()
    gl.glGenFramebuffers(1,byref(mirror));gl.glBindFramebuffer(0x8D40,mirror)
    gl.glActiveTexture(33991);gl.glGenTextures(1,byref(tex));gl.glBindTexture(3553,tex)
    gl.glTexStorage2D(3553,max(mw,mh).bit_length(),0x8058,mw,mh)
    for prop,value in [(10241,9987),(10242,33071),(10243,33071)]:gl.glTexParameteri(3553,prop,value)
    gl.glFramebufferTexture2D(0x8D40,0x8CE0,3553,tex,0)
    gl.glGenRenderbuffers(1,byref(dep));gl.glBindRenderbuffer(0x8D41,dep)
    gl.glRenderbufferStorage(0x8D41,0x81A6,mw,mh)
    gl.glFramebufferRenderbuffer(0x8D40,0x8D00,0x8D41,dep)
    assert gl.glCheckFramebufferStatus(0x8D40)==0x8CD5
    gl.glBindFramebuffer(0x8D40,multi if samples else 0)
def outline(index):
    import re
    parts=re.findall(r"`(#version 300 es[^`]+)`",html.split('function selectionPass(')[1].split('  function target()')[0])
    edge=link(parts[0]);screen=link(parts[2],parts[1])
    offset,count,*_,base=draws[index]
    gl.glUseProgram(edge)
    for k in ['eye','R','U','F','scale','shift']:
        v=(c_float*3)();gl.glGetUniformfv(prog,uniform(k),v)
        (gl.glUniform2fv if k in ('scale','shift') else gl.glUniform3fv)(gl.glGetUniformLocation(edge,k.encode()),1,v)
    gl.glBindVertexArray(pages[base])
    tex=c_uint();fb=c_uint()
    gl.glActiveTexture(33995);gl.glGenTextures(1,byref(tex));gl.glBindTexture(3553,tex)
    gl.glTexStorage2D(3553,1,33190,W,H)
    for prop,value in [(10241,9728),(10240,9728),(10242,33071),(10243,33071)]:gl.glTexParameteri(3553,prop,value)
    gl.glGenFramebuffers(1,byref(fb));gl.glBindFramebuffer(36160,fb)
    gl.glFramebufferTexture2D(36160,36096,3553,tex,0)
    gl.glDrawBuffers(1,byref(c_uint(0)));gl.glReadBuffer(0)
    assert gl.glCheckFramebufferStatus(36160)==36053
    gl.glClear(256)
    typ=5123 if buffers['indexSize']==2 else 5125
    gl.glDrawElements(4,count,typ,ptr(offset))
    gl.glBindFramebuffer(36160,multi if samples else 0)
    gl.glDepthMask(0);gl.glDepthFunc(515);gl.glEnable(3042);gl.glBlendFunc(770,771)
    gl.glUseProgram(screen);gl.glUniform1i(gl.glGetUniformLocation(screen,b'shape'),11)
    gl.glUniform1f(gl.glGetUniformLocation(screen,b'sizePx'),c_float(2));gl.glDrawArrays(4,0,3)
    gl.glUseProgram(edge)
    f=np.frombuffer(base64.b64decode(buffers['index']),dtype='<u'+str(buffers['indexSize']),count=count,offset=offset).reshape(-1,3)
    ln=f[:,[0,1,1,2,2,0]].tobytes()
    buf=c_uint();gl.glGenBuffers(1,byref(buf));gl.glBindBuffer(34963,buf)
    gl.glBufferData(34963,len(ln),ln,35044);gl.glDrawElements(1,count*2,typ,ptr(0))
    gl.glBindBuffer(34963,element);gl.glDisable(3042);gl.glDepthMask(1);gl.glDepthFunc(513);gl.glUseProgram(prog)
    gl.glDeleteFramebuffers(1,byref(fb));gl.glDeleteTextures(1,byref(tex));gl.glDeleteBuffers(1,byref(buf))
    gl.glDeleteProgram(edge);gl.glDeleteProgram(screen)
    if enabled:gl.glActiveTexture(33991)

def view(name,x,y,z,a,b,*optics,face=None):
    F,cx,cy=optics or (916.48,768,512)
    zoom=min(H/1024,max(W/1536,H*.63/1024))
    gl.glUniform2f(uniform('scale'),c_float(2*F*zoom/W),c_float(2*F*zoom/H))
    gl.glUniform2f(uniform('shift'),c_float(2*(cx-768)*zoom/W),c_float(2*(512-cy)*zoom/H))
    v=c_float(128/255 if face and capture_stage in (2,4) else 0)
    gl.glClearColor(v,v,v,c_float(1))
    use=not face and not scan and enabled and z>plane+.004
    for stage in ((1,2) if use else (0,)):
        flip=-1 if stage==1 else 1
        z_eye=2*plane-z if stage==1 else z
        def reflection(program):
            if plane is None:return
            gl.glUniform1i(gl.glGetUniformLocation(program,b'reflectionPass'),stage)
            gl.glUniform1i(gl.glGetUniformLocation(program,b'planarMap'),7 if stage==2 else 2)
            gl.glUniform4fv(gl.glGetUniformLocation(program,b'viewport'),1,(c_float*4)(0,0,W,H))
        reflection(prog)
        if stage==1:
            gl.glBindTexture(3553,0);gl.glBindFramebuffer(0x8D40,mirror);gl.glViewport(0,0,mw,mh)
        elif stage==2:
            gl.glBindFramebuffer(0x8D40,multi if samples else 0)
            gl.glBindTexture(3553,tex);gl.glGenerateMipmap(3553);gl.glViewport(0,0,W,H)
        gl.glClear(16640)
        for key,vec in [('eye',(x,y,z_eye)),('R',(cos(a),-sin(a),0)),('U',(-sin(a)*sin(b),-cos(a)*sin(b),flip*cos(b))),('F',(sin(a)*cos(b),cos(a)*cos(b),flip*sin(b)))]:
            gl.glUniform3fv(uniform(key),1,(c_float*3)(*vec))
        if face:
            for k,vv in zip(['F','R','U'],face):gl.glUniform3fv(uniform(k),1,(c_float*3)(*vv))
            gl.glUniform2f(uniform('scale'),c_float(1),c_float(1))
            gl.glUniform2f(uniform('shift'),c_float(0),c_float(0))
        tx=(max(768,512*W/H)+abs(cx-768))/F
        ty=(512+abs(cy-512))/F
        switched=False
        for idx,(offset,count,X,Y,Z,r,gate,base) in enumerate(draws):
            if idx==target and job.get("remove"):continue
            pivot=(X,Y,Z)
            if idx==target:
                X,Y,Z=offset3+np.array(pivot)
                r*=max(sizes)
            if face:
                rel=(X-x,Y-y,Z-z)
                proj=lambda axis:sum(axis[j]*rel[j] for j in range(3))
                if proj(face[0])+r<0 or max(abs(proj(face[1])),abs(proj(face[2])))>proj(face[0])+1.415*r:continue
            if not face and not os.getenv('NO_CULL'):
                if target<0 and stage!=1 and isinstance(gate,list) and y<gate[1] and (x-gate[0])*gate[2]<gate[3]*(gate[1]-y):continue
                dx,dy,dz=X-x,Y-y,flip*(Z-z_eye)
                along=sin(a)*dx+cos(a)*dy
                depth=cos(b)*along+sin(b)*dz
                if depth+r<.03:continue
                if abs(cos(a)*dx-sin(a)*dy)>max(0,depth)*tx+r*(1+tx*tx)**.5:continue
                if abs(cos(b)*dz-sin(b)*along)>max(0,depth)*ty+r*(1+ty*ty)**.5:continue
            if gate=='local' and not switched:
                switched=True
                gl.glUseProgram(special)
                reflection(special)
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
            def loc(key):return gl.glGetUniformLocation(special if switched else prog,key.encode())
            gl.glUniform1i(loc('drawID'),idx+1)
            gl.glUniform1i(loc('transformed'),int(idx==target))
            if idx==target:
                gl.glUniform3fv(loc('pivot'),1,(c_float*3)(*pivot))
                gl.glUniform3fv(loc('center'),1,(c_float*3)(X,Y,Z))
                for key,matrix in [('model',basis*sizes[:,None]),('normalMatrix',basis/sizes[:,None])]:
                    gl.glUniformMatrix3fv(loc(key),1,0,(c_float*9)(*matrix.ravel()))
            gl.glBindVertexArray(pages[base])
            gl.glDrawElements(4,count,5123 if buffers['indexSize']==2 else 5125,ptr(offset))
        if switched:gl.glUseProgram(prog)
    if face:return
    if 'OUTLINE' in os.environ:
        outline(int(os.environ['OUTLINE']))
    if os.getenv('BENCH'):
        gl.glFinish()
        return
    pixels=create_string_buffer(W*H*4)
    if samples:
        gl.glBindFramebuffer(0x8CA9,single)
        gl.glBlitFramebuffer(0,0,W,H,0,0,W,H,0x4000,0x2600)
        gl.glBindFramebuffer(0x8D40,single)
    gl.glReadPixels(0,0,W,H,6408,5121,pixels)
    if samples:gl.glBindFramebuffer(0x8D40,multi)
    assert not gl.glGetError()
    img=Image.frombytes('RGBA',(W,H),pixels.raw).convert('RGB').transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    assert scan>=7 or np.asarray(img).std()>1, 'Empty output'
    img.save(sys.argv[2]+str(name)+'.png')
    print(profile,name,img.size,round(np.asarray(img).mean(),2),flush=True)
capture_stage=0
all_rest=bool(os.getenv('ALL_REST')) or 'function touchesFace(' not in html
def recapture():
    global target
    # Same orientations, capture radius and diffuse encoding as the player.
    frames=[((1,0,0),(0,-1,0),(0,0,1)),((-1,0,0),(0,1,0),(0,0,1)),
            ((0,1,0),(1,0,0),(0,0,1)),((0,-1,0),(-1,0,0),(0,0,1)),
            ((0,0,1),(1,0,0),(0,-1,0)),((0,0,-1),(1,0,0),(0,1,0))]
    points=[np.asarray(t['q']['p']) for t in job['lights']]
    extra=0
    if target>=0:
        p=np.asarray(draws[target][2:5]);extra=draws[target][5]
        points.extend([p,p+offset3])
    indices=[i for i,r in enumerate(probes) if any(np.linalg.norm(p-np.array(r['p']))<=rig[i,0,3]+2+extra for p in points)]
    side=int(os.getenv('CAPTURE_SIZE',buffers['profiles'][profile].get('captureSize',64)))
    fb=c_uint();gl.glGenFramebuffers(1,byref(fb));gl.glBindFramebuffer(36160,fb)
    for key,fmt in [(36064,32856),(36096,33190)]:
        rb=c_uint();gl.glGenRenderbuffers(1,byref(rb));gl.glBindRenderbuffer(36161,rb)
        gl.glRenderbufferStorage(36161,fmt,side,side);gl.glFramebufferRenderbuffer(36160,key,36161,rb)
    assert gl.glCheckFramebufferStatus(36160)==36053
    gl.glViewport(0,0,side,side)
    gl.glActiveTexture(33994);captures=c_uint();gl.glGenTextures(1,byref(captures));gl.glBindTexture(35866,captures)
    gl.glTexStorage3D(35866,side.bit_length(),32856,side,side,144)
    for prop,value in [(10241,9987),(10242,33071),(10243,33071)]:gl.glTexParameteri(35866,prop,value)
    delta=bool(hybrid and uniform('deltaCount')>=0)
    if delta:
        scratch=c_uint()
        gl.glActiveTexture(33998);gl.glGenTextures(1,byref(scratch));gl.glBindTexture(3553,scratch)
        gl.glTexStorage2D(3553,1,32856,12*side,12*side);gl.glTexParameteri(3553,10241,9728)
    def mode(stage):
        global capture_stage
        capture_stage=stage
        for shader in (special,prog):
            if not shader:continue
            gl.glUseProgram(shader)
            if stage==4:gl.glUniform2i(gl.glGetUniformLocation(shader,b'restOffset'),ox,oy)
            for key,value in [(b'captureMode',stage),(b'diffuseOnly',int(bool(stage))),(b'scan',-1 if stage else scan),(b'captures',10),(b'useCaptures',int(not stage)),
                              (b'restFace',14 if delta else 2),(b'deltaCount',len(job.get('lights',[])))]:
                gl.glUniform1i(gl.glGetUniformLocation(shader,key),value)
    edited=target
    rest_passes=0
    def changed(i,face):
        if edited<0:return False
        if all_rest:return True
        xyz=np.array(draws[edited][2:5])-probes[i]['p']
        def intersects(p,r):
            z,x,y=np.asarray(face)@p
            return z+r>=0 and max(abs(x),abs(y))<=z+1.415*r
        radius=draws[edited][5]
        return intersects(xyz,radius) or (not job.get('remove') and intersects(xyz+offset3,radius*max(sizes)))
    for i in indices:
        for n,face in enumerate(frames):
            pair=delta and changed(i,face)
            if pair:
                rest_passes+=1
                target=-1;mode(3)
                view(None,*probes[i]['p'],0,0,face=face)
                gl.glActiveTexture(33998)
                ox,oy=(6*i+n)%12*side,(6*i+n)//12*side
                gl.glCopyTexSubImage2D(3553,0,ox,oy,0,0,side,side)
                target=edited
            mode((4 if pair else 2) if delta else 1)
            view(None,*probes[i]['p'],0,0,face=face)
            gl.glActiveTexture(33994)
            gl.glCopyTexSubImage3D(35866,0,0,0,i*6+n,0,0,side,side)
        rig[i,2,3]=i+24*delta
    gl.glGenerateMipmap(35866);mode(0)
    gl.glActiveTexture(33993);gl.glTexSubImage2D(3553,0,0,0,5,96,6408,5126,rig.tobytes())
    gl.glBindFramebuffer(36160,multi if samples else 0)
    gl.glActiveTexture(33991);gl.glViewport(0,0,W,H)
    assert not gl.glGetError()
    return dict(probes=len(indices), faces=6*len(indices), side=side,
                passes=6*len(indices)+rest_passes, rest=rest_passes)
if job and os.getenv('RECAPTURE'):
    if os.getenv('CAPTURE_STATS'):
        import time
        gl.glFinish()
        start=time.perf_counter()
        stats=recapture()
        gl.glFinish()
        stats['elapsedMs']=round((time.perf_counter()-start)*1000,2)
        print(json.dumps(stats))
    else:recapture()
for i,v in enumerate(buffers['views']):
    if len(sys.argv)>3 and str(i) not in sys.argv[3:]:continue
    if os.getenv('BENCH'):
        import time
        times=[]
        for n in range(int(os.environ['BENCH'])+5):
            start=time.perf_counter()
            view(i,*v['pose'])
            if n>=5:times.append((time.perf_counter()-start)*1000)
        assert not gl.glGetError()
        print(sys.argv[1],i,profile,(W,H),'median/p95 ms',np.round(np.percentile(times,[50,95]),2))
    else:view(i,*v['pose'])
