"""Compare stratified solar estimates against rotated 4096-ray integration."""
import sys
from pathlib import Path
exec(Path('sunlight.py').read_text().split('lib.sunlight(N,')[0])
old=np.array(Image.open(sys.argv[1]))
new=np.array(Image.open(out/'sun.png'))
# Exclude padded chart borders and choose independently of the camera.
pick=np.flatnonzero(((new>0)&(new<255))|((old>0)&(old<255)))
points=np.random.default_rng(312).choice(pick,4096,replace=False)
mask.flat[points]=1
lib.sunlight(N,len(F),V.ctypes.data,F.ctypes.data,cast.ctypes.data,light.ctypes.data,
             math.tan(sun['angle']/2),mask.ctypes.data,4096)
# Need separate coverage tag for unoccupied UV padding. A second call with
# different input sentinel identifies texels the integrator did not touch.
maybe=points[mask.flat[points]==1]
probe=np.zeros_like(mask);probe.flat[maybe]=2
lib.sunlight(N,len(F),V.ctypes.data,F.ctypes.data,cast.ctypes.data,light.ctypes.data,
             math.tan(sun['angle']/2),probe.ctypes.data,4096)
valid=points[~np.isin(points,maybe[probe.flat[maybe]==2])]
r={'samples':len(valid),'rays':4096}
for name,a in [('previous',old),('current',new)]:
    err=abs(a.flat[valid].astype('i')-mask.flat[valid])
    r[name]=dict(mae=float(err.mean()),p95=float(np.percentile(err,95)),peak=int(err.max()))
(out/'solar-test.json').write_text(json.dumps(r,indent=2))
print(r)
