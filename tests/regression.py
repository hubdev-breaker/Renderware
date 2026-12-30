"""Reproduce the 3.22 → 3.23 parity check using two sets of standalone HTMLs."""
from pathlib import Path
import argparse, json, os, subprocess, sys
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1]
cases = json.loads((root/'tests/edits.json').read_text())
edits = ('off','color','light','move','remove')
env = dict(os.environ, OPENBLAS_NUM_THREADS='1', LP_NUM_THREADS='4', SIZE='384x256',
           PROFILE='medium', SCAN='0', MSAA='0', ADAPTIVE='0', COMPACT='0')
for k in ['BENCH','HYBRID','PREVIEW','RECAPTURE','NO_REFLECTION','WARM','LEGACY']:
    env.pop(k, None)


def run(*args, **settings):
    subprocess.run(list(map(str, args)), cwd=root, check=True, env={**env, **settings})


def extract(path):
    return json.JSONDecoder().raw_decode(path.read_text().split('const assets=',1)[1])[0]


def frames(source, dest, name, index):
    dest.mkdir(parents=True,exist_ok=True)
    def render(suffix, *views, **options):
        run(sys.executable, 'tests/render.py', source, dest/(name+'-'+suffix+'-'), *views, **options)
    for profile in ['light','medium','maximum']:
        render(profile,PROFILE=profile)
    render('msaa',MSAA='4')
    for x,y in ['01','10','11']:
        render(x+y,index,COMPACT=x,ADAPTIVE=y)
    for channel in range(1,8):
        render('scan'+str(channel),index,SCAN=str(channel))


def identical(a, b):
    with Image.open(a) as old, Image.open(b) as new:
        assert old.size==new.size==(384,256) and old.mode==new.mode=='RGB'
        pixels=np.asarray(new)
        assert np.array_equal(np.asarray(old),pixels), (a,b)
        return pixels


def compare(before, after, work, verify):
    results={}
    for name,case in cases.items():
        orig=before/(name+'.html')
        current=after/(name+'.html')
        old,new=extract(orig),extract(current)
        # 3.22 stored the two material tables under lighting and aux, and kept
        # compiler-only seam inputs. Patches, textures and every GLSL variant stay exact.
        if 'assetVersion' not in old:
            old['materials']=dict(main=old['lighting'].pop('materials'),local=old.pop('aux'))
            old.pop('borders')
            old.update(assetVersion=1,surfaceLayout=[256,4])
        assert old.keys()==new.keys()
        for key in new:
            assert old[key]==new[key], (name,key)
        results[name]={'fields':len(new),'cameras':len(new['views']),'hybrid':{}}
        if not verify:
            for label,config in [('legacy',old),('final',new)]:
                dest=work/label
                dest.mkdir(parents=True,exist_ok=True)
                (dest/(name+'.json')).write_text(json.dumps({k:config[k] for k in
                    ('catalog','draws','occluders','lighting','title')}))
            for label,source in [('prev',orig),('run',current)]:
                frames(source,work/label/'frames',name,case['view'])
        del new,old
    if not verify:
        run('node','tests/edits.cjs',work/'legacy',before/'runtime/lighting')
        run('node','tests/edits.cjs',work/'final')
        (work/'dyn').mkdir(exist_ok=True)
    for name,case in cases.items():
        baseline=work/'prev/frames'
        candidate=work/'run/frames'
        files={p.name for p in baseline.glob(name+'-*.png')}
        assert len(files)==4*results[name]['cameras']+10
        assert files=={p.name for p in candidate.glob(name+'-*.png')}
        for file in files:
            identical(baseline/file,candidate/file)
        results[name]['static']=len(files)
        for op in edits:
            stem=name+'-'+op
            job=work/'final'/(stem+'.job')
            assert job.read_bytes()==(work/'legacy'/job.name).read_bytes(),stem
            v=case['view']
            if not verify:
                run(sys.executable,'tests/render.py',after/(name+'.html'),work/'dyn'/stem,v,
                    HYBRID=str(job),RECAPTURE='1')
            image=identical(root/'docs/gi'/(stem+'-new.png'),work/'dyn'/(stem+str(v)+'.png'))
            with Image.open(root/'docs/gi'/(stem+'-ref.png')) as cycles:
                mae=float(np.abs(np.asarray(cycles,dtype=float)-image).mean())
            results[name]['hybrid'][op]={'changed_pixels':0,'mae_cycles_255':round(mae,5)}
    print(json.dumps(results,indent=2))
    (work/'parity.json').write_text(json.dumps(results,indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ['before','after','work']:
        parser.add_argument(key,type=Path)
    parser.add_argument('--verify',action='store_true',help='Only compare an existing run')
    a=parser.parse_args()
    compare(a.before.resolve(),a.after.resolve(),a.work.resolve(),a.verify)
