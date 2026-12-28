"""Reproducible dense vs sparse and angular ablations, including two unseen views."""
from pathlib import Path
import json,os,sys,subprocess
from PIL import Image
import numpy as np
from angular import experiment

out=Path('out')
def read(file):return json.loads(Path(file).read_text())
def pixel(path):return np.asarray(Image.open(path).convert('RGB'),'i')
def render(mode,source):
    target=out/mode/source
    target.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,'verify.py','research'],env=dict(os.environ,PROFILE=mode,TRIAL=source),check=True)

if __name__=='__main__':
    experiment(out)
    report={'angular':read(out/'angular.json'),'visibility':read(out/'visibility.json'),'profiles':{}}
    poses={**read('views.json'),**read('holdout.json')}
    for mode in ('light','medium','maximum'):
        scores={}
        variants=['dense','compact']
        if mode=='maximum':variants+=['half','adaptive']
        for variant in variants:render(mode,variant)
        for key in poses:
            images={v:pixel(out/mode/v/(key+'.png')) for v in variants}
            record={}
            ref=out/(key+'-cycles.png')
            if ref.exists():
                target=pixel(ref)
                if mode=='maximum' and key in read('holdout.json'):
                    Image.fromarray(np.hstack([target,images['compact']]).astype('u1')).save(out/(key+'-cycles-pair.jpg'),quality=94)
            for label,im in images.items():
                delta=abs(im-images['dense'])
                record[label]=dict(peak=int(delta.max()),changed_pixels=int(np.any(delta,axis=2).sum()))
                if ref.exists():
                    err=abs(target-im)
                    record[label].update(mae=round(float(err.mean()),7),p95=int(np.percentile(err,95)))
            scores[key]=record
        report['profiles'][mode]=scores
        print(mode,'changed pixels',sum(q['compact']['changed_pixels'] for q in scores.values()),flush=True)
    (out/'research.json').write_text(json.dumps(report,indent=2))
    assert all(q['compact']['changed_pixels']==0 for scores in report['profiles'].values() for q in scores.values())
