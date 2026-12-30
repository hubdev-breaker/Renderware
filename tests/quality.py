"""Render paired views, signed probe tests and ten edits of a release.
python tests/quality.py /path/to/3.24/standalone build /tmp/results
Use ALL_VIEWS=1 SPP=96 with cycles_edits.py to populate results/ref.
"""
from pathlib import Path
import json,sys,subprocess
from regression import run,extract,cases,edits,env

def render(before,build,work):
    for sub in ('jobs','static','baseline','old','new','hybrid','fixed','control'):
        (work/sub).mkdir(parents=True,exist_ok=True)
    jobs=work/'jobs'
    for name in cases:
        data=extract(build/(name+'.html'))
        (jobs/(name+'.json')).write_text(json.dumps({k:data[k] for k in ('title','draws','catalog','occluders','lighting')}))
        del data
    run('node','tests/edits.cjs',jobs)
    with (work/'angular.json').open('w') as out:
        subprocess.run([sys.executable,'tests/angular.py',before/'Casa.html',build/'Casa.html'],env=env,stdout=out,check=True)
    for folder,src,dst in [(build,'new','static'),(before,'old','baseline')]:
        for scan in [0,1,7]:
            run(sys.executable,'tests/stains.py',folder/'Casa.html',work/src/(str(scan)+'-'),
                FRAME_ONLY='1',SCAN=str(scan),SIZE='451x768')
        for name in cases:
            run(sys.executable,'tests/render.py',folder/(name+'.html'),work/dst/(name+'-'))
    stats={}
    for mode in ('hybrid','control','fixed'):
        for edit in edits:
            if mode=='control' and edit!='move':continue
            for name,case in cases.items():
                stem=name+'-'+edit
                opts={'PREVIEW' if mode=='fixed' else 'HYBRID':str(jobs/(stem+'.job'))}
                if mode=='control':opts['ALL_REST']='1'
                args=[sys.executable,'tests/render.py',build/(name+'.html'),work/mode/stem,str(case['view'])]
                proc=subprocess.run(args,env=dict(env,RECAPTURE='1',CAPTURE_STATS='1',**opts),stdout=subprocess.PIPE,text=True,check=True)
                item=next(json.loads(line) for line in proc.stdout.splitlines() if line.startswith('{"probes":'))
                stats[mode+'-'+stem]=item
                print(mode,stem,item,flush=True)
                (work/'captures.json').write_text(json.dumps(stats,indent=2)+'\n')

if __name__=='__main__':
    render(*(Path(arg).resolve() for arg in sys.argv[1:]))
