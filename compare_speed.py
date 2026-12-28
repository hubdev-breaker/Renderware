"""Run against a prepared 3.10 checkout and the current release on the same device."""
from pathlib import Path
import subprocess,sys,statistics,os,json
old=Path(sys.argv[1]).resolve()
r={'sequence':['3.10','3.12','3.12','3.10'],'conditions':{},'median_ms':{}}
for mode,size in [('light','1280x720'),('medium','1920x1080'),('maximum','1920x1080')]:
    for version in r['sequence']:
        root=old if version=='3.10' else Path.cwd()
        subprocess.run([sys.executable,'bench.py'],env=dict(os.environ,PROFILE=mode,SIZE=size,TRIAL='dense'),cwd=root,check=True)
        run=json.loads((root/f'out/bench-{mode}-{size}.json').read_text())
        r['conditions'].setdefault(mode+'-'+version,[]).append(run)
    for key,trials in r['conditions'].items():
        samples=sum((x['frame_ms'] for x in trials),[])
        room=sum((x['bedroom']['frame_ms'] for x in trials),[])
        r['median_ms'][key]=dict(common=round(statistics.median(samples),3),bedroom=round(statistics.median(room),3))
    Path('out/speed.json').write_text(json.dumps(r,indent=2))
print(r['median_ms'])
