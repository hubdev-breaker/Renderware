"""Score every variant on unchanged cameras. The compiler never sees these references."""
import json,hashlib,sys
from pathlib import Path
import numpy as np
from PIL import Image
from research import read,render
from radiance_atlas import bake

out=Path('out')
modes=('light','medium','maximum')
variants=('dense','compact','atlas','both')
def pixels(path):return np.asarray(Image.open(path).convert('RGB'),dtype='i2')
def score(d):return round(float(d.mean()),7)
def evaluate():
    poses={**read('views.json'),**read('holdout.json')}
    prior=read('baseline312.json')
    zones=read('comparison.json')['regions']
    stats={'atlas':read(out/'radiance.json'),'profiles':{},'summary':{}}
    for mode in modes:
        rows=stats['profiles'][mode]={}
        for key in poses:
            images={v:pixels(out/mode/v/(key+'.png')) for v in variants}
            base=images['dense'];adapt=images['atlas']
            assert np.array_equal(images['compact'],base) and np.array_equal(images['both'],adapt)
            delta=abs(adapt-base)
            row=rows[key]=dict(max=int(delta.max()),diff=score(delta),pixels_changed=int(np.any(delta,axis=2).sum()))
            old=prior['profiles'][mode].get(key,{})
            row['hashes']={v:hashlib.sha256(images[v].astype('u1').tobytes()).hexdigest() for v in ('dense','atlas')}
            if old:row['same_as_312']=row['hashes']==old['hashes']
            if not (out/(key+'-cycles.png')).exists():continue
            ref=pixels(out/(key+'-cycles.png'))
            if 'dense' in old:row['previous']=old['dense']
            row.update(dense=score(abs(base-ref)),adaptive=score(abs(adapt-ref)))
            row['regions']={}
            for label,zone in zones.items():
                if zone['view']!=key:continue
                x,y,a,b=zone['box']
                row['regions'][label]={v:score(abs(images[v][y:b,x:a]-ref[y:b,x:a])) for v in ('dense','atlas')}
        summary={k:round(float(np.mean([r[k] for r in rows.values() if k in r and 'previous' in r])),7) for k in ('previous','dense','adaptive','diff')}
        summary['max']=max(r['max'] for r in rows.values())
        summary['changed_from_312']=[k for k,r in rows.items() if r.get('same_as_312') is False]
        summary['new_views']={k:rows[k]['dense'] for k in ('objects','glass')}
        summary['adaptive_delta_all']=score(np.array([r['diff'] for r in rows.values()]))
        print(mode,summary,flush=True)
        stats['summary'][mode]=summary
        assert len([r for r in rows.values() if 'dense' in r])==12
        assert summary['adaptive_delta_all']<.15
        assert max(abs(r['adaptive']-r['dense']) for r in rows.values() if 'dense' in r)<.01
    (out/'evaluation.json').write_text(json.dumps(stats,indent=2))
if __name__=='__main__':
    if '--score-only' not in sys.argv:
        bake(out,benchmark=True)
        for mode in modes:
            for variant in variants:render(mode,variant)
    evaluate()
