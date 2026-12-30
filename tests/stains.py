"""Compare matched portrait captures. Arguments: old Casa.html, new Casa.html,
folder with corner.png produced by CORNER=1 SPP=192 and tests/cycles_edits.py.
"""
import json,os,subprocess,sys,shutil
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter
root=Path(__file__).resolve().parents[1]
out=root/'docs/gi'
if os.getenv('FRAME_ONLY'):
    script=Path(__file__).with_name('render.py').read_text()
    exec(script.split("for i,v in enumerate(buffers['views']):")[0])
    view('portrait',-.28278832687526156,1.0227358638718613,1.427,2.3515924901923446,.32,801.7777777777777,768,512)
    raise SystemExit
work=Path(sys.argv[3])
masks={'left':[104,410,224,563],'right':[320,399,415,577],'ceiling':[208,169,390,227]}
def measure(path):
    rgb=np.asarray(Image.open(path).convert('RGB'),float)
    assert rgb.shape==(768,451,3)
    y=rgb@[.2126,.7152,.0722]
    band=gaussian_filter(y,2)-gaussian_filter(y,11)
    return {k:round(float(band[b:d,a:c].std()),4) for k,(a,b,c,d) in masks.items()}
values={}
for version,src in zip(['320','321'],sys.argv[1:3]):
    for name,scan in [('render',0),('light',7)]:
        key=name+version
        path=out/(key+'-portrait.png')
        subprocess.run([sys.executable,__file__,src,str(out/(key+'-'))],check=True,
            env=dict(os.environ,FRAME_ONLY='1',SIZE='451x768',PROFILE='medium',MSAA='0',SCAN=str(scan)))
        values[key]=measure(path)
ref=out/'cycles-portrait.png'
shutil.copyfile(work/'corner.png',ref)
values['cycles']=measure(ref)
result=dict(method='Std. dev. of luma bandpass DoG(2,11) in display code values. Bounds xyxy exclusive. Not an absolute noise or image quality score.',regions=masks,values=values)
print(json.dumps(result,indent=2))
(out/'portrait.json').write_text(json.dumps(result,indent=2)+'\n')
