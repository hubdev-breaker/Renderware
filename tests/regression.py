"""Compare one earlier standalone file against the rebuilt example, in identical GLES."""
from pathlib import Path
import json,sys,tempfile,os,subprocess
from PIL import Image
import numpy as np
def payload(p):
    return json.JSONDecoder().raw_decode(p.read_text().split('const assets=',1)[1])[0]
old=payload(Path(sys.argv[1]))
new=payload(Path(sys.argv[2]))
if 'poses' in old:
    old['views']=[dict(pose=v) for v in old['poses'].values()]
    old['side']=1024
    for profile in old['profiles'].values():profile['small']=profile['atlas']==2048
assert [v['pose'] for v in old['views']]==[v['pose'] for v in new['views']]
report={'identical':{k:new[k]==old[k] for k in ('mesh','index','draws','tiles','field','map','sun','distance','localMap')}}
with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)
    base=path/'old.html'
    base.write_text('const assets='+json.dumps(old))
    for profile in ['medium','maximum','light']:
        for key,src in [('old',base),('new',Path(sys.argv[2]))]:
            subprocess.run([sys.executable,Path(__file__).with_name('render.py'),src,path/key],
                env=dict(os.environ,SIZE='540x360',PROFILE=profile,LP_NUM_THREADS='2'),check=True,stdout=subprocess.DEVNULL)
        scores={}
        for i,v in enumerate(new['views']):
            a,b=(np.asarray(Image.open(path/f'{key}{i}.png'),dtype=float) for key in ('old','new'))
            scores[v['label']]=dict(mae=round(float(abs(a-b).mean()),6),max=int(abs(a-b).max()))
        report[profile]=scores
        print(profile,sum(x['max']==0 for x in scores.values()),len(scores),flush=True)
Path(sys.argv[3]).write_text(json.dumps(report,indent=2,ensure_ascii=False))
