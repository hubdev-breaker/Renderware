"""Score quality.py results against Cycles and the 3.24 gallery. No image processing in the renderer."""
from pathlib import Path
import sys,json,shutil
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
from regression import cases,edits,root
from sweep import ssim

work=Path(sys.argv[1]).resolve()
gallery=root/'docs/gi'
publish='--gallery' in sys.argv
dataset=json.loads((gallery/'data.js').read_text().split('=',1)[1].strip().rstrip(';'))
old,new='3.24','3.25'
def rgb(path,size=(384,256)):
    with Image.open(path) as im:
        assert im.size==size and im.mode=='RGB',path
        return np.asarray(im,dtype=float)
def mae(diff):return round(float(np.abs(diff).mean()),6)
def mean(rows):
    return {key:round(float(np.mean([r[key] for r in rows])),6) for key in rows[0]}
def avg(rows):return {v:mean([r[v] for r in rows]) for v in rows[0]}

def portrait():
    areas={'left':[104,410,224,563],'right':[320,399,415,577],'ceiling':[208,169,390,227]}
    results=dict(regions=areas)
    for scan,key in [(0,'render'),(1,'pigment'),(7,'light')]:
        results[key]={}
        for v,src in [(old,'old'),(new,'new')]:
            path=work/src/f'{scan}-portrait.png'
            y=rgb(path,(451,768))@[.2126,.7152,.0722]
            band=gaussian_filter(y,2)-gaussian_filter(y,11)
            row={k:round(float(band[b:d,a:c].std()),5) for k,(a,b,c,d) in areas.items()}
            row['trimMeanGradient']=mae(np.diff(y[165:240,86:139],axis=0))
            results[key][v]=row
            if publish and (v==new or scan==0):
                shutil.copyfile(path,gallery/(key+v.replace('.','')+'-portrait.png'))
    return results

feet={'Casa':[161,135,260,164],'Aurea':[0,155,112,194]}
def score():
    static={}
    dynamic={}
    control={}
    for name,case in cases.items():
        v=case['view']
        refs=list((work/'ref').glob(name+'-*.png'))
        assert len(refs)==(16 if name=='Casa' else 10)
        for i in range(len(refs)):
            key=f'{name}-{i}'
            ref=rgb(work/'ref'/(key+'.png'))
            row=static[key]={}
            for label,folder in [(old,'baseline'),(new,'static')]:
                frame=rgb(work/folder/(key+'.png'))
                row[label]=dict(image=mae(frame-ref),ssim=round(float(ssim(frame,ref)),6))
        ref0=rgb(gallery/(name+'-base-ref.png'))
        original=work/'static'/f'{name}-{v}.png'
        A=rgb(work/'baseline'/f'{name}-{v}.png')
        B=rgb(original)
        assert np.array_equal(A,rgb(gallery/(name+'-base-new.png')))
        baseline={old:A-ref0,new:B-ref0,'pre3.25':B-ref0}
        if publish:shutil.copyfile(original,gallery/(name+'-base-quality.png'))
        results=dataset[name]['results']
        for field in ('quality','fixed'):results['base'][field]=dict(image=mae(B-ref0),delta=0)
        for edit in edits:
            key=name+'-'+edit
            row=dynamic[key]={}
            ref=rgb(gallery/(key+'-ref.png'))
            for version,folder,ext in [(old,None,'current'),(new,'hybrid','quality'),('pre3.25','fixed','fixed')]:
                path=work/folder/(key+str(v)+'.png') if folder else gallery/(key+'-current.png')
                diff=rgb(path)-ref
                scores=dict(image=mae(diff),delta=mae(diff-baseline[version]))
                if version!=old:
                    results[edit][ext]=dict(scores)
                    if publish:shutil.copyfile(path,gallery/(key+'-'+ext+'.png'))
                row[version]=scores
                if edit=='move':
                    x,y,u,w=feet[name]
                    scores['feetRegion']=mae(diff[y:w,x:u])
                    scores['feetDelta']=mae((diff-baseline[version])[y:w,x:u])
                    if version==new:
                        pair=rgb(work/'control'/(key+str(v)+'.png'))
                        error=np.abs(rgb(path)-pair)
                        control[name]=dict(selectiveVsAll=mae(error),peak=int(error.max()),allVsCycles=mae(pair-ref))
                        assert error.mean()<.05 and error.max()<=4
    report=dict(static=static,edits=dynamic,feetRegions=feet,control=control,
                staticMean=avg(list(static.values())),editMean=avg(list(dynamic.values())),
                portrait=portrait())
    for k,path in [('angular','angular.json'),('captures','captures.json'),('visibility','rays2/visibility.json')]:
        report[k]=json.loads((work/path).read_text())
    report['method']=dict(previous=old,current=new,reference='Cycles CPU',staticSpp=96,editsSpp=256,
        portraitSpp=192,profile='Medium',resolution=[384,256],msaa=0,
        units='RGB and delta MAE in code values 0..255, SSIM on luma, angular MAE 0..1',
        angularOrder=[old,new],captureNote='Single runs with concurrent work. Use latency for paired timings.')
    if (work/'latency.json').is_file():
        report['latency']=json.loads((work/'latency.json').read_text())
    assert len(report['captures'])==22
    for name in cases:
        full=report['captures']['control-'+name+'-move']
        selective=report['captures']['hybrid-'+name+'-move']
        assert full['faces']==selective['faces'] and full['passes']>selective['passes']>selective['faces']
    for key in ('staticMean','editMean','portrait','control'):print(key,report[key])
    assert len(static)==26 and len(dynamic)==10
    text=json.dumps(report,indent=2)+'\n'
    (work/'scores.json').write_text(text)
    if publish:
        (gallery/'data.js').write_text('const dataset='+json.dumps(dataset,indent=2,ensure_ascii=False)+';\n')
        (root/'docs/regression325.json').write_text(text)

if __name__=='__main__':score()
