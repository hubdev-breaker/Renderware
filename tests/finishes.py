"""Compare matched poses using two standalone builds and Mesa."""
from pathlib import Path
import os,sys,tempfile,json,subprocess
root=Path(__file__).resolve().parents[1]
folder=root/'docs/surfaces'
folder.mkdir(exist_ok=True)
cases={
 'Casa':{'corner':[0,6.48,1.8,.42,.32,1750,310,830],
         'leather':json.loads((root/'examples/atrium/scene.json').read_text())['views'][9]['pose'][:5]+[1520,768,512]},
 'Aurea':{'upholstery':[-1.59,-.86,.903,.22,-.13,1460,768,512],
          'curtains':[.12,1.796,1.85,.95,.24,1240,768,512],
          'plaster':[2.36,.24,2.167,1.951,.116,1240,768,512],
          'sofa':[-.86,-.94,1.123,1.08,-.158,1300,768,512]}
}
for scene,views in cases.items():
    if len(sys.argv)>2 and scene!=sys.argv[2]:continue
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        d=Path(tmp)
        for label,base in [('before',Path(sys.argv[1])),('after',root/'build')]:
            data=json.JSONDecoder().raw_decode((base/(scene+'.html')).read_text().split('const assets=',1)[1])[0]
            data['views']=[dict(label=k,pose=v) for k,v in views.items()]
            def render(keys):
                page=d/'comparison.html'
                page.write_text('const assets='+json.dumps(data))
                subprocess.run([sys.executable,root/'tests/render.py',page,d/'out',*map(str,range(len(keys)))],env=dict(os.environ,SIZE='960x640',PROFILE='medium',COMPACT='0',ADAPTIVE='0',MSAA='4',LP_NUM_THREADS='2'),check=True)
                for i,k in enumerate(keys):(d/f'out{i}.png').replace(folder/f'{k}-{label}.png')
            render(list(views))
            if scene=='Casa':
                src=data['fs']['medium']
                anchor='vec3 irradiance=exp2(lightmap*5.)-1.;'
                assert src.count(anchor)==1
                for name,expr in [('light','sqrt(irradiance)*.6'),('pigment','sqrt(base)')]:
                    data['fs']['medium']=src.replace(anchor,anchor+'pixel=vec4('+expr+',1.);return;')
                    render([name])
