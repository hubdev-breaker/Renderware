from pathlib import Path
import base64,json
out=Path('out')
def data(f,prefix=''):
    return prefix+base64.b64encode((out/f).read_bytes()).decode('ascii')
assets=dict(lut=data('view.png','data:image/png;base64,'),vs=Path('room.vert').read_text(),fs=Path('room.frag').read_text(),mesh=data('mesh'),index=data('index'),map=data('light.png','data:image/png;base64,'),tiles=[data('t%d.jpg'%i,'data:image/jpeg;base64,') for i in range(7)])
html=Path('player.html').read_text()
for name,code in [('MOTION',Path('motion.js').read_text()),('RUNTIME',Path('runtime.js').read_text()),('ASSETS',json.dumps(assets))]:
    html=html.replace('__'+name+'__',code)
(out/'Casa.html').write_text(html)

