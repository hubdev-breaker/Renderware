"""Portrait camera regression. Compare two strips 3..8 pixels from the return."""
import os,sys,math,numpy as np
from PIL import Image
from pathlib import Path
os.environ.update(PROFILE='light',SIZE='691x1374')
x,y,z,a,b=1.0927236,1.14596106,1.3081276,.69234157,.54230095
cam=(-2.69+x,14.48+y,2.76-z,a+math.pi,b,691*.84*1024/(1374*.63),768,512)
code=Path(__file__).with_name('render.py').read_text().split("for i,v in enumerate(buffers['views']):")[0]
exec(code+"\nview(0,*cam)",dict(cam=cam))
im=np.array(Image.open(sys.argv[2]+'0.png')).mean(2)
rows=np.arange(1010,1200)
d=(x*math.sin(a)+y*math.cos(a))/(math.cos(b)-math.sin(b)*(687-rows-.5)/(691*.84))
col=345.5+691*.84*(x*math.cos(a)-y*math.sin(a))/d
def side(sign):return im[rows[:,None],(col[:,None]+sign*np.arange(3,9)).astype(int)].mean()
print('L/R gap (0-255)',abs(side(-1)-side(1)))
