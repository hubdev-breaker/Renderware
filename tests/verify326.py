"""Compare the two working folders using 3.25's archived Cycles references.

python tests/verify326.py /path/to/3.25/build build /tmp/check
Use --score-only after rendering to recompute the numbers without a GPU.
"""
import argparse
from pathlib import Path
import json,sys,hashlib
import numpy as np
from PIL import Image
from regression import run,extract,cases,edits,root
from sweep import ssim

def render(old,current,work):
    for version,source in [('old',old),('current',current)]:
        jobs=work/version
        jobs.mkdir(exist_ok=True,parents=True)
        for name in cases:
            build=source/(name+'.html')
            data=extract(build)
            (jobs/(name+'.json')).write_text(json.dumps({k:data[k] for k in ('title','catalog','draws','lighting','occluders')}))
            del data
        run('node',source.parent/'tests/edits.cjs',jobs)
    frames=work/'renders'
    frames.mkdir(exist_ok=True)
    for name,case in cases.items():
        for profile in ('medium','light','maximum'):
            for prefix,build in [('',current),('old-',old)]:
                run(sys.executable,'tests/render.py',build/(name+'.html'),frames/(prefix+name+'-'+profile+'-'),PROFILE=profile)
        for op in edits:
            stem=name+'-'+op
            run(sys.executable,'tests/render.py',current/(name+'.html'),frames/stem,case['view'],
                HYBRID=str(work/'current'/(stem+'.job')),RECAPTURE='1')

def score(old,current,work,jobdir='current'):
    frames=work/'renders'
    out={'static':{},'edits':{}}
    def rgb(path):
        with Image.open(path) as image:
            assert image.size==(384,256) and image.mode=='RGB',path
            return np.asarray(image,dtype=float)
    def mae(diff):
        return round(float(np.abs(diff).mean()),6)
    for name,case in cases.items():
        older=extract(old/(name+'.html'))
        candidate=extract(current/(name+'.html'))
        assert older==candidate, name+' resource changes'
        count=len(older['views'])
        del older,candidate
        for profile in ('medium','light','maximum'):
            for i in range(count):
                key=name+'-'+profile+'-'+str(i)+'.png'
                a=rgb(frames/('old-'+key));b=rgb(frames/key)
                assert np.array_equal(a,b),key
            out['static'][name+'-'+profile]=dict(views=count,changedPixels=0)
        gallery=root/'docs/gi'
        ref0=rgb(gallery/(name+'-base-ref.png'))
        before=rgb(frames/(name+'-medium-'+str(case['view'])+'.png'))
        assert np.array_equal(before,rgb(gallery/(name+'-base-quality.png')))
        for op in edits:
            stem=name+'-'+op
            job=(work/jobdir/(stem+'.job')).read_bytes()
            assert job==(work/'old'/(stem+'.job')).read_bytes(),stem
            image=rgb(frames/(stem+str(case['view'])+'.png'))
            assert np.array_equal(image,rgb(gallery/(stem+'-quality.png'))),stem
            ref=rgb(gallery/(stem+'-ref.png'))
            pre=rgb(gallery/(stem+'-fixed.png'))
            def row(pixels):
                return dict(mae=mae(pixels-ref),delta=mae((pixels-before)-(ref-ref0)),ssim=round(float(ssim(pixels,ref)),6))
            out['edits'][stem]=dict(changedPixels=0,jobSHA256=hashlib.sha256(job).hexdigest(),
                                    hybrid=row(image),preArchived=row(pre))
    out['mean']={label:{key:round(float(np.mean([r[label][key] for r in out['edits'].values()])),6)
                        for key in ['mae','delta','ssim']} for label in ['hybrid','preArchived']}
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ['old','current','work']:parser.add_argument(key,type=Path)
    parser.add_argument('--score-only',action='store_true')
    parser.add_argument('--jobs',default='current')
    args=parser.parse_args()
    paths=[s.resolve() for s in (args.old,args.current,args.work)]
    if not args.score_only:render(*paths)
    report=score(*paths,args.jobs)
    (paths[-1]/'images.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['mean'])
