"""Compare generated GLSL with independent path-traced controls and ablations."""
from pathlib import Path
exec(Path('verify.py').read_text().split('prog=gl.glCreateProgram()')[0].replace('W,H=1080,720','W,H=480,360'))
prog=gl.glCreateProgram()
for name,kind in [('studio.vert',35633),('studio.frag',35632)]:
    code=Path(name).read_text().replace('// SURFACE',Path('surface.glsl').read_text())
    s=gl.glCreateShader(kind)
    gl.glShaderSource(s,1,byref(c_char_p(code.encode())),None)
    gl.glCompileShader(s);msg=create_string_buffer(8192)
    gl.glGetShaderInfoLog(s,8192,None,msg)
    ok=c_int();gl.glGetShaderiv(s,35713,byref(ok));assert ok.value,msg.value
    gl.glAttachShader(prog,s)
gl.glLinkProgram(prog);gl.glGetProgramiv(prog,35714,byref(ok));assert ok.value
gl.glUseProgram(prog)
def loc(k):return gl.glGetUniformLocation(prog,k.encode())
gl.glUniform2f(loc('resolution'),c_float(W),c_float(H))
def draw(q,angle=0):
    for k,v in dict(q,azimuth=angle).items():
        if k=='name':continue
        if isinstance(v,list):gl.glUniform3fv(loc(k),1,(c_float*3)(*v))
        else:gl.glUniform1f(loc(k),c_float(v))
    gl.glDrawArrays(4,0,3)
    b=create_string_buffer(W*H*4)
    gl.glReadPixels(0,0,W,H,6408,5121,b)
    assert gl.glGetError()==0
    return np.frombuffer(b.raw,'u1').reshape(H,W,4)[::-1,:,:3].astype('i2')
folder=Path('out') if Path('out/surfaces.json').exists() else Path('studio')
report={}
y,x=np.ogrid[:H,:W]
inside=(x-W/2)**2+(y-H/2)**2<115**2
for i,q in enumerate(json.load(open(folder/'surfaces.json'))):
    target=np.asarray(Image.open(folder/f'studio-{i}.png').convert('RGB'))
    a=draw(q)
    assert np.array_equal(draw(q),a) and np.any(draw(q,1)!=a)
    Image.fromarray(a.astype('u1')).save(f'out/sample-{i}.png')
    def err(a):return round(float(abs(a-target)[inside].mean()),4)
    row=dict(mae=err(a),disabled={})
    for k in ('subsurface','transmission','anisotropy','coat','absorption'):
        if not np.any(q[k]):continue
        b=draw({**q,k:[0.,0.,0.] if k=='absorption' else 0.})
        assert np.any(b!=a)
        row['disabled'][k]=err(b)
    report[q['name']]=row
print(report)
Path('out/material-results.json').write_text(json.dumps(report,indent=2))
