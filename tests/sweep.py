"""Static regression against Cycles. Build folders contain standalone HTMLs.

python tests/sweep.py /tmp/sweep ../standalone-319 ../standalone-320 ./standalone-321
python tests/sweep.py /tmp/sweep --score-only
"""
from pathlib import Path
import argparse,json,os,subprocess,sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
root=Path(__file__).resolve().parents[1]
scenes={'Casa':'atrium/scene.blend','Aurea':'aurea/salon.blend'}
runs={'static319':('3.19',0),'static320':('3.20',0),
      'static321':('3.21',0),'ms321':('3.21',4),'ms320':('3.20',4)}

def render(work,builds):
    def run(*cmd,**env):
        subprocess.run(list(map(str,cmd)),cwd=root,env={**os.environ,**env},check=True)
    for name,src in scenes.items():
        run('blender','-b',root/'examples'/src,'-t',5,'--python-exit-code',1,'-P','tests/cycles_edits.py',
            '--',work/'views',ALL_VIEWS='1',SPP='96')
        for folder,(version,msaa) in runs.items():
            path=work/folder
            path.mkdir(parents=True,exist_ok=True)
            run(sys.executable,'tests/render.py',builds[version]/(name+'.html'),path/(name+'-'),
                PROFILE='medium',SIZE='384x256',MSAA=str(msaa),LP_NUM_THREADS='2')

def ssim(a,b):
    # Display-referred luma. Gaussian 11x11 support and valid pixels only.
    def mean(x):return gaussian_filter(x,1.5,truncate=3.5)[5:-5,5:-5]
    a,b=(x@[.2126,.7152,.0722] for x in [a,b])
    x,y=mean(a),mean(b)
    c1,c2=2.55**2,7.65**2
    structure=(2*(mean(a*b)-x*y)+c2)/(mean(a*a)-x*x+mean(b*b)-y*y+c2)
    return np.mean((2*x*y+c1)/(x*x+y*y+c1)*structure)

def score(work):
    out=dict(reference='Blender Cycles CPU, 96 spp, seed 320, no denoising',profile='Medium',
             size=[384,256],renderer='Mesa GLES 3',metrics=['RGB MAE / 255','luma SSIM'],runs={})
    def read(path):
        with Image.open(path) as im:
            assert im.size==(384,256) and im.mode=='RGB'
            return np.asarray(im,dtype=float)
    for folder,(version,msaa) in runs.items():
        rows=[]
        for name,src in scenes.items():
            scene=json.loads((root/'examples'/src).with_name('scene.json').read_text())
            for i,v in enumerate(scene['views']):
                f=f'{name}-{i}.png'
                a=read(work/'views'/f)
                b=read(work/folder/f)
                rows.append(dict(scene=name,view=i,label=v['label'],mae=round(float(np.mean(abs(a-b))),6),ssim=round(float(ssim(a,b)),6)))
        avg={k:round(float(np.mean([r[k] for r in rows])),6) for k in ('mae','ssim')}
        out['runs'][folder]=dict(version=version,msaa=msaa,mean=avg,frames=rows)
        print(version,msaa,len(rows),avg)
    for prefix in ('static','ms'):
        a,b=[out['runs'][prefix+t]['frames'] for t in ('320','321')]
        print(prefix,'lower MAE',sum(x['mae']<y['mae'] for x,y in zip(b,a)),
              'higher SSIM',sum(x['ssim']>y['ssim'] for x,y in zip(b,a)))
    (root/'docs/gi/static.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('work',type=Path)
    parser.add_argument('builds',type=Path,nargs='*')
    parser.add_argument('--score-only',action='store_true')
    args=parser.parse_args()
    if not args.score_only:
        if len(args.builds)!=3:parser.error('Provide build directories for 3.19, 3.20 and 3.21')
        render(args.work.resolve(),dict(zip(['3.19','3.20','3.21'],[p.resolve() for p in args.builds])))
    score(args.work.resolve())
