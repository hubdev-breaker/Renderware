"""Compare two sets of standalone releases to each other and the immutable Cycles frames."""
import argparse
import base64
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image

from regression import cases, edits, extract, frames, identical, root, run


def image(path):
    with Image.open(path) as im:
        assert im.size == (384, 256) and im.mode == 'RGB'
        return np.asarray(im, dtype=np.float64)


def check_fields(a,b):
    # Only receiver albedo changed. Validate positions, normals, irradiance,
    # ownership and all other render inputs (including every shader) exactly.
    before = a['occluders'].pop('surfaces')
    after = b['occluders'].pop('surfaces')
    assert a == b and before['side'] == after['side']
    count = 0
    for k in ['main','aux']:
        old,new = (base64.b64decode(v[k]) for v in (before,after))
        if not old and not new:
            continue
        size = (before['side'] if k == 'main' else before['side']//2)**2
        samples, remainder = divmod(len(old)-2*size,14)
        assert not remainder and len(old)==len(new)
        start = 2*size+8*samples
        end = start+3*samples
        assert old[:start]==new[:start] and old[end:]==new[end:]
        count += int(np.any(np.frombuffer(old[start:end],'u1').reshape(-1,3)
                            !=np.frombuffer(new[start:end],'u1').reshape(-1,3),axis=1).sum())
    return count


def score(work, before, build, render):
    result = {}
    for name,case in cases.items():
        old,new = before/(name+'.html'), build/(name+'.html')
        a,b = extract(old),extract(new)
        inputs = {k:b[k] for k in ('title','catalog','draws','occluders','lighting')}
        jobs = work/(name+'.json')
        if render:
            jobs.write_text(json.dumps(inputs))
            frames(old,work/'baseline',name,case['view'])
            frames(new,work/'static',name,case['view'])
        else:
            assert inputs==json.loads(jobs.read_bytes())
        result[name] = dict(receiversChanged=check_fields(a,b), static=0, hybrid={})
        del a,b
    if render:
        run('node','tests/edits.cjs',work)
    for name,case in cases.items():
        v=case['view']
        paths=sorted((work/'baseline').glob(name+'-*.png'))
        assert len(paths)==len(extract(build/(name+'.html'))['views'])*4+10
        for path in paths:
            identical(path,work/'static'/path.name)
        result[name]['static']=len(paths)
        original = image(root/'docs/gi'/(name+'-base-new.png'))
        assert np.array_equal(original,image(work/'static'/(name+'-medium-'+str(v)+'.png')))
        bias = original-image(root/'docs/gi'/(name+'-base-ref.png'))
        for op in edits:
            stem=name+'-'+op
            if render:
                run(sys.executable,'tests/render.py',build/(name+'.html'),work/stem,v,
                    HYBRID=str(work/(stem+'.job')), RECAPTURE='1')
            target=image(root/'docs/gi'/(stem+'-ref.png'))
            def scores(p):
                diff=image(p)-target
                return dict(image=round(float(np.abs(diff).mean()),5),
                            delta=round(float(np.abs(diff-bias).mean()),5))
            result[name]['hybrid'][op] = {
                '3.23':scores(root/'docs/gi'/(stem+'-new.png')),
                '3.24':scores(work/(stem+str(v)+'.png'))}
    rows=[row for name in cases for row in result[name]['hybrid'].values()]
    result['mean']={v:{k:round(float(np.mean([r[v][k] for r in rows])),5)
                       for k in ('image','delta')} for v in ('3.23','3.24')}
    (work/'fidelity.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['mean'])


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline',type=Path,help='3.23 standalone HTML directory')
    p.add_argument('build',type=Path)
    p.add_argument('work',type=Path)
    p.add_argument('--verify',action='store_true',help='Score existing captures')
    args=p.parse_args()
    args.work.mkdir(parents=True,exist_ok=True)
    score(args.work.resolve(),args.baseline,args.build,not args.verify)
