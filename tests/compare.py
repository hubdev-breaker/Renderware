"""Generate and score both GI variants and the previous release against Cycles.

python3 tests/compare.py OUT_DIR BUILD_DIR OLD_DIR
BUILD_DIR contains standalone Casa.html and Aurea.html. OLD_DIR contains
the 3.19 HTML files and its core/ directory. Existing frames can be scored
with --score-only. The generated PNGs are not filtered or resampled.
"""
from pathlib import Path
import argparse,json,subprocess,os,sys,shutil
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]
cases=json.loads((root/'tests/edits.json').read_text())
edits=['base','off','color','light','move','remove']
modes=['pre','legacy','new']
def run(*cmd,**env):
    subprocess.run(list(map(str,cmd)),cwd=root,env={**os.environ,**env},check=True)

def render(work,build,old):
    for sub in ['quality','legacy','settled','final']:(work/sub).mkdir(parents=True,exist_ok=True)
    for name,case in cases.items():
        src=root/'examples'/('atrium/scene.blend' if name=='Casa' else 'aurea/salon.blend')
        run('blender','-b',src,'-t','6','--python-exit-code','1','-P','tests/cycles_edits.py','--',work/'quality',SPP='256')
        data=json.JSONDecoder().raw_decode((build/f'{name}.html').read_text().split('const assets=',1)[1])[0]
        for sub in ['final','legacy']:
            if sub=='legacy':
                data=json.JSONDecoder().raw_decode((old/f'{name}.html').read_text().split('const assets=',1)[1])[0]
            cfg={k:data[k] for k in ['catalog','draws','occluders','lighting','title']}
            (work/sub/f'{name}.json').write_text(json.dumps(cfg))
    run('node','tests/edits.cjs',work/'legacy',old/'core')
    run('node','tests/edits.cjs',work/'final')
    for mode in modes:
        for name,c in cases.items():
            scene=(old if mode=='legacy' else build)/f'{name}.html'
            for edit in edits:
                env=dict(SIZE='384x256',PROFILE='medium',RECAPTURE='1',LP_NUM_THREADS='3')
                if edit!='base':
                    job=work/('legacy' if mode=='legacy' else 'final')/f'{name}-{edit}.job'
                    env['PREVIEW' if mode=='pre' else 'HYBRID']=str(job)
                run(sys.executable,'tests/render.py',scene,work/'settled'/f'{name}-{edit}-{mode}',c['view'],**env)

def score(work,dest):
    dest.mkdir(exist_ok=True,parents=True)
    def frame(src,key):
        with Image.open(src) as im:
            assert im.size==(384,256) and im.mode=='RGB'
            data=np.asarray(im,dtype=float)
        if key:shutil.copyfile(src,dest/(key+'.png'))
        return data
    def mae(a):return round(float(np.abs(a).mean()),5)
    result={}
    for name,c in cases.items():
        v=c['view']
        manifest=root/'examples'/('atrium' if name=='Casa' else 'aurea')/'scene.json'
        scene=json.loads(manifest.read_text())
        results={};originals={}
        result[name]=dict(view=v,camera=scene['views'][v]['label'],results=results)
        def step(k):return ' / '.join(f'{x:g}'.replace('.',',') for x in c[k])+' m'
        descriptions=dict(base='Cena original sem edições.',off=f'{c["lamp"]} com potência zero.',
            color=f'{c["lamp"]} com multiplicadores RGB lineares de 0,18 / 0,48 / 1.',
            light=f'{c["lamp"]} com deslocamento XYZ de {step("lightStep")}.',
            move=f'{c["object"]} com deslocamento XYZ de {step("objectStep")}.',
            remove=f'{c["object"]} fora da cena e do cálculo de visibilidade.')
        for edit in edits:
            key=f'{name}-{edit}'
            ref=frame(work/'quality'/(key+'.png'),key+'-ref')
            row=results[edit]=dict(caption=descriptions[edit])
            if edit=='base':ref0=ref
            else:
                rig=json.loads((work/'final'/(key+'.json')).read_text())
                row['change']=dict(scene=rig['scene'])
                if rig['objects']:row['change']['object']=rig['objects'][0]
                else:row['change']['light']=rig['lights'][c['emitter']]
            for mode in modes:
                f=key+'-'+mode
                img=frame(work/'settled'/(f+str(v)+'.png'),f if edit!='base' or mode!='pre' else None)
                if edit=='base':
                    originals[mode]=img
                    if mode=='new':assert np.array_equal(originals['pre'],img)
                row[mode]=dict(image=mae(img-ref),delta=mae((img-originals[mode])-(ref-ref0)))
            print(name,edit,'  '.join('%s %.2f / %.2f'%(k,row[k]['image'],row[k]['delta']) for k in modes))
    rows=[r for scene in result.values() for k,r in scene['results'].items() if k!='base']
    for m in modes:
        print(m,'average image / delta',*(np.mean([r[m][k] for r in rows]) for k in ['image','delta']))
    for k in ['image','delta']:
        print('3.20 improvements',k,*[sum(r['new'][k]<r[m][k] for r in rows) for m in modes[:-1]])
    (dest/'data.js').write_text('const dataset='+json.dumps(result,ensure_ascii=False,indent=2)+';\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('work',type=Path)
    parser.add_argument('build',type=Path,nargs='?')
    parser.add_argument('old',type=Path,nargs='?')
    parser.add_argument('--score-only',action='store_true')
    args=parser.parse_args()
    if not args.score_only:render(args.work.resolve(),args.build.resolve(),args.old.resolve())
    score(args.work.resolve(),root/'docs/gi')
