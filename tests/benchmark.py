"""Benchmark prepared and cold edits separately from steady state draws.

Run after tests/compare.py. Arguments: work, current build, previous build.
"""
from pathlib import Path
import json,os,sys,subprocess,re,statistics
root=Path(__file__).resolve().parents[1]
out,build,old=[Path(s).resolve() for s in sys.argv[1:4]]
env={**os.environ,'OPENBLAS_NUM_THREADS':'1','LP_NUM_THREADS':'4','SIZE':'384x256','PAIRS':'20','PROFILE':'medium'}
def run(*args,**opts):
    r=subprocess.run([str(x) for x in args],cwd=root,env={**env,**opts},stdout=subprocess.PIPE,text=True,check=True)
    print(r.stdout,flush=True)
    return r.stdout
timings=[]
for key in ['3.20','3.21','3.21','3.20']:
    previous=key=='3.20'
    raw=run('node','tests/edits.cjs',out/('legacy' if previous else 'final'),
            *( [old/'core'] if previous else [] ),WARM='' if previous else '1')
    times={s+'-'+t:int(ms) for s,t,ms in re.findall(r'(\w+) (\w+) (\d+) ms',raw)}
    assert len(times)==(10 if previous else 12)
    timings.append(dict(version=key,times=times))
summary={}
for key in ['3.20','3.21']:
    rows=[t['times'] for t in timings if t['version']==key]
    mid={k:statistics.mean(r[k] for r in rows) for k in rows[0]}
    cost=sum(t for k,t in mid.items() if not k.endswith('-prepare'))
    summary[key]=dict(timings=mid,meanEdit=round(cost/10,2),meanWithPreparation=round(sum(mid.values())/10,2))
print(summary,flush=True)
data=dict(unit='ms',transport=dict(environment='Node, ABBA, 5 jobs per scene, 3.21 prepares the static graph separately. Excludes transfers and probe GPU time.',jobs=timings,summary=summary),drawing=dict(environment='Mesa GLES, CPU, four threads, Medium, 384x256, 6 warmup pairs + 20 alternating pairs. No MSAA or browser composition.',runs=[]))
def save():(root/'docs/gi/benchmark.json').write_text(json.dumps(data,indent=2)+'\n')
save()
for edited in [False,True]:
    for name,camera in [('Casa','2'),('Aurea','0')]:
        opts={'CAMERA':camera}
        if edited:opts.update(RECAPTURE='1',COMPARE_JOB=str(out/'final'/(name+'-light.job')))
        path=name+'.html'
        raw=run(sys.executable,'tests/paired.py',(build if edited else old)/path,build/path,**opts)
        m=re.search(r'Median ms \[([^\]]+)\] p95 ms \[([^\]]+)\] median paired change % ([-.0-9]+)',raw)
        assert m,raw
        data['drawing']['runs'].append(dict(scene=name,comparison='3.21 pre vs hybrid, moved light' if edited else '3.20 vs 3.21, static',median=list(map(float,m[1].split())),p95=list(map(float,m[2].split())),changePercent=float(m[3])))
        save()
