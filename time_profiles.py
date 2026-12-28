"""Paired ABBA measurements, synchronous GLES drawing. No readback."""
import subprocess,sys,os,json,statistics
from pathlib import Path
out=Path('out')
report={'order':['dense','atlas','atlas','dense'],'runs':{},'median_ms':{}}
for mode,size in [('light','1280x720'),('medium','1920x1080'),('maximum','1920x1080')]:
    runs={'dense':[],'atlas':[]}
    for label in report['order']:
        subprocess.run([sys.executable,'bench.py'],check=True,
                       env=dict(os.environ,PROFILE=mode,SIZE=size,TRIAL=label))
        runs[label].append(json.loads((out/f'bench-{mode}-{size}.json').read_text()))
    report['runs'][mode]=runs
    for label,pair in runs.items():
        report['median_ms'][mode+'-'+label]={
            'common':round(statistics.median(sum([s['frame_ms'] for s in pair],[])),3),
            'bedroom':round(statistics.median(sum([s['bedroom']['frame_ms'] for s in pair],[])),3)}
    (out/'timing.json').write_text(json.dumps(report,indent=2))
print(report['median_ms'])
