"""Time the same 12 poses in a surfaceless Mesa context, with no image readback.
Run from a project containing the prepared out/ data and its own verify.py.
"""
from pathlib import Path
import time,os,json,statistics
profile=os.getenv('PROFILE','max')
width,height=(1365,768) if profile=='light' else (1920,1080)
# Load the local release's shader, uploader and draw call, including 3.5 unchanged.
src=Path('verify.py').read_text().split('    pixels=create_string_buffer')[0]
assert 'gl.glDrawElements' in src and 'W,H=1080,720' in src
src=src.replace('W,H=1080,720','W,H=width,height').replace('c_float(F/768)','c_float(F/512*H/W)').replace('c_float(cx/768-1)','c_float((cx/768-1)*1.5*H/W)')
exec(src)
gl.glGetString.restype=c_char_p
renderer=gl.glGetString(7937).decode()
views=json.loads(Path('views.json').read_text())
def measure(pose):
    start=time.perf_counter()
    view('bench',*pose)
    gl.glFinish()
    elapsed=(time.perf_counter()-start)*1000
    assert gl.glGetError()==0
    return round(elapsed,2)
for name in ('room','hall','chair'):measure(views[name])
timings=[measure(pose) for _ in range(2) for pose in views.values()]
result=dict(renderer=renderer,profile=profile,dimensions=[W,H],frames=len(timings),
            median_ms=statistics.median(timings),mean_ms=round(statistics.mean(timings),2),
            order=list(views),frame_ms=timings)
print(json.dumps(result),flush=True)
Path('out/bench-'+profile+'.json').write_text(json.dumps(result,indent=2))
