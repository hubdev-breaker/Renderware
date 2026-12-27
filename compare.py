"""Compare independent camera renders in display space. No registration or exposure fit."""
import numpy as np,json
from pathlib import Path
from PIL import Image
out=Path('out')
report={}
for source in ['cycles','medium','light','baked','without_probes']:
    report[source]={}
    for name in json.loads(Path('views.json').read_text()):
        path=out/(name+'-'+('cycles' if source in ('medium','light','without_probes') else source)+'.png')
        if not path.exists():continue
        inputs=[out/'mesh',Path('views.json')]
        if source=='baked':inputs.append(out/'light.png')
        if any(src.stat().st_mtime>path.stat().st_mtime for src in inputs):
            raise ValueError('Stale reference, render again: '+str(path))
        pair=[Image.open(p).convert('RGB') for p in [path,out/(name+{'medium':'-medium','light':'-light','baked':'-diffuse','without_probes':'-noField'}.get(source,'')+'-web.png')]]
        assert pair[0].size==pair[1].size==(1080,720)
        metrics={}
        for factor in [1,6]:
            A,B=[np.asarray(im.resize((1080//factor,720//factor),Image.Resampling.BOX),'f') for im in pair]
            metrics['mae_rgb_8bit_'+str(factor)]=round(float(np.mean(abs(A-B))),3)
        print(source,name,metrics)
        report[source][name]=metrics
        if source in ('medium','light','without_probes'):continue
        combo=Image.new('RGB',(2160,720))
        for i,im in enumerate(pair):combo.paste(im,(i*1080,0))
        combo.save(out/(name+'-'+source+'-pair.jpg'),quality=94)
    if report[source]:
        print('mean',source,np.mean([list(x.values()) for x in report[source].values()],axis=0))
regions={
    'sun_on_floor':('room',(590,516,1000,681)),
    'sun_on_wall':('hall',(763,286,924,477)),
    'armrest':('chair',(359,273,446,345)),
    'table':('chair',(299,320,355,374)),
    'contact':('chair',(378,421,629,488))
}
report['regions']={}
for key,(name,box) in regions.items():
    def crop(tag):
        return np.asarray(Image.open(out/(name+'-'+tag+'.png')).convert('RGB').crop(box),'f')
    target=crop('cycles')
    report['regions'][key]=dict(view=name,box=box,mae_rgb_8bit={k:round(float(abs(crop(k)-target).mean()),3)
                                    for k in ['web','medium-web','light-web']})
print(report['regions'])
(out/'comparison.json').write_text(json.dumps(report,indent=2))

# A texture-sensitive diagnostic, not a noise estimate for the entire picture.
# Compare a flat plaster crop in both render outputs away from edges.
noise={}
for name,box in [('hall',(70,40,224,196)),('room',(408,96,552,174))]:
    row={}
    for source in ('raw','cycles','web'):
        image=np.asarray(Image.open(out/(name+'-'+source+'.png')).convert('L').crop(box),'f')
        high=image[1:,1:]-image[:-1,1:]-image[1:,:-1]+image[:-1,:-1]
        row[source]=float(np.median(abs(high))/.67449/2)
        row[source+'_rms']=float(np.sqrt(np.mean(high**2))/2)
    noise[name]=dict(box=box,values=row)
print('Flat patch',noise)
(out/'noise.json').write_text(json.dumps(noise,indent=2))
