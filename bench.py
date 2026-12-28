"""Offline timing for an unpacked Casa checkout. Run this script from its project root."""
from pathlib import Path
import time,os,json,statistics,sys
sys.path.insert(0,str(Path.cwd()))
profile=os.getenv('PROFILE','medium')
width,height=map(int,os.getenv('SIZE','1920x1080').split('x'))
# Reuse each release's own GLES setup and draw code. Stop before glReadPixels.
src=Path('verify.py').read_text().split('    pixels=create_string_buffer')[0]
assert 'gl.glDrawElements' in src and 'W,H=1080,720' in src
src=src.replace('W,H=1080,720','W,H=width,height').replace('c_float(F/768)','c_float(F/512*H/W)').replace('c_float(cx/768-1)','c_float((cx/768-1)*1.5*H/W)')
exec(src)
gl.glGetString.restype=c_char_p
renderer=gl.glGetString(7937).decode()
views=json.loads(Path('views.json').read_text())
names=['hall','room','chair','handle','corner','table','return','door','rear','detail']
def measure(pose):
    start=time.perf_counter()
    view('bench',*pose)
    gl.glFinish()
    elapsed=(time.perf_counter()-start)*1000
    assert gl.glGetError()==0
    return round(elapsed,2)
for name in ('room','hall','chair'):measure(views[name])
timings=[measure(views[name]) for _ in range(2) for name in names]
result=dict(renderer=renderer,profile=profile,dimensions=[W,H],frames=len(timings),
            median_ms=round(statistics.median(timings),3),mean_ms=round(statistics.mean(timings),2),
            order=names,frame_ms=timings)
print(profile,W,H,result['median_ms'],result['mean_ms'],flush=True)
Path(f'out/bench-{profile}-{W}x{H}.json').write_text(json.dumps(result,indent=2))
if 'bedroom' in views:
    new=['bedroom','bed']
    for name in new:measure(views[name])
    extra=[measure(views[name]) for _ in range(4) for name in new]
    detail=['objects','glass']
    for name in detail:measure(views[name])
    local=[measure(views[name]) for _ in range(6) for name in detail]
    result['detail']=dict(order=detail,frame_ms=local,median_ms=round(statistics.median(local),3),p95_ms=round(float(np.percentile(local,95)),3))
    result['bedroom']=dict(order=new,frame_ms=extra,median_ms=round(statistics.median(extra),3))
    Path(f'out/bench-{profile}-{W}x{H}.json').write_text(json.dumps(result,indent=2))
