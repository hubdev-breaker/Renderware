"""Measure cold capture passes with a warmed shader cache, without other test loads.
Usage: python tests/capture_cost.py build /tmp/results [pairs]
"""
from pathlib import Path
import json,statistics,subprocess,sys
from regression import cases,env

build=Path(sys.argv[1]).resolve()
work=Path(sys.argv[2]).resolve()
count=int(sys.argv[3]) if len(sys.argv)>3 else 3
assert count>=2
results={}
for name,case in cases.items():
    key=name+'-move'
    values={'full':[],'selective':[]}
    samples={}
    for index in range(count+1):
        for policy in (('full','selective') if index%2==0 else ('selective','full')):
            options=dict(env,RECAPTURE='1',CAPTURE_STATS='1',LP_NUM_THREADS='3',
                         HYBRID=str(work/'jobs'/(key+'.job')))
            if policy=='full':options['ALL_REST']='1'
            else:options.pop('ALL_REST',None)
            cmd=[sys.executable,'tests/render.py',build/(name+'.html'),work/'control'/(key+policy),str(case['view'])]
            output=subprocess.check_output(cmd,env=options,text=True)
            item=next(json.loads(line) for line in output.splitlines() if line.startswith('{"probes":'))
            elapsed=item.pop('elapsedMs')
            assert samples.setdefault(policy,item)==item
            if index:values[policy].append(elapsed)
            print(name,index,policy,item['passes'],elapsed,flush=True)
    assert samples['full']['faces']==samples['selective']['faces']
    assert samples['full']['passes']>samples['selective']['passes']
    for policy,t in values.items():
        samples[policy].update(ms=t,medianMs=statistics.median(t))
    results[name]=samples
    (work/'latency.json').write_text(json.dumps(results,indent=2)+'\n')
