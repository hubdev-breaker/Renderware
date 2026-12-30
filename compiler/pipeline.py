"""Compile into a shared store and publish the scene manifest last."""
from pathlib import Path
import subprocess,tempfile,json,shutil,sys,os,hashlib
from contracts.manifest import validate
from contracts.rig import read
from compiler.lighting.selective import plan,merge

root=Path(__file__).resolve().parents[1]
backend=root/'compiler/blender'
native=root/'compiler/lighting'

def fingerprint(src, config, folder=None):
    digest=hashlib.sha256(src.read_bytes())
    digest.update(json.dumps(config.get('transport',{}),sort_keys=True).encode())
    if 'local.json' in config.get('resources',{}):
        digest.update(((folder or src.parent)/config['resources']['local.json']).read_bytes())
    return digest.hexdigest()

def compile_scene(manifest,dest,reuse=False,spp=24,size=2048,rig=None,selective=False):
    manifest,dest=manifest.resolve(),dest.resolve()
    if dest.suffix != '.rw':raise ValueError('Expected a .rw manifest')
    spec=json.loads(manifest.read_text())
    validate(spec)
    if selective and rig is None:raise ValueError('--selective requires --rig')
    if rig is not None:
        if reuse:raise ValueError('A final lighting bake cannot reuse stale diffuse passes')
        spec['rig']=read(rig,spec['title'])
        # Portal proofs depend on both occluders and target bounds.
        if spec['rig']['objects']:spec.pop('portals',None)
    source=manifest.parent/spec['source']
    if dest in {source.resolve(),manifest,rig.resolve() if rig else None}:raise ValueError('Output would overwrite input')
    signature=fingerprint(source,spec,manifest.parent)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        path=Path(tmp)
        out=path/'out'
        out.mkdir()
        cache=manifest.parent/'transport'
        names=['lighting.json','volume.json','light.png','distance.png','field.png','sun.png','direct.png','indirect.png']
        has_page='localProbe' in spec.get('transport',{})
        if has_page:names+=['local.png','page.json']
        if reuse or selective:
            cert=json.loads((cache/'manifest.json').read_text())
            size=cert.get('size')
            if size not in (256,512,1024,2048,4096):raise ValueError('Invalid cached resolution')
            if signature!=cert['input']:raise ValueError('Stale transport: source or settings changed')
            if set(cert['files'])!=set(names):raise ValueError('Invalid cache contents')
            for name,sha in cert['files'].items():
                if Path(name).name!=name or hashlib.sha256((cache/name).read_bytes()).hexdigest()!=sha:
                    raise ValueError('Invalid cached file '+name)
                shutil.copyfile(cache/name,out/name)
            from PIL import Image
            for png in ('direct','indirect','light','sun'):
                with Image.open(cache/(png+'.png')) as im:
                    expected=cert.get('passSize',size) if png in ('direct','indirect') else size
                    if expected not in (256,512,1024,2048,4096) or im.size!=(expected,expected):raise ValueError('Wrong cached dimensions')
        work={}
        if selective:
            work=plan(out,spec['rig'])
            spec['work']=work
            reuse=work['kind'] in ('probes','unchanged')
            print('Selective',json.dumps(work),flush=True)
        local=spec.get('resources',{}).get('local.json')
        if local:shutil.copyfile(manifest.parent/local,out/'local.json')
        (path/'scene.json').write_text(json.dumps(spec,allow_nan=False))
        def run(*args,pass_name="main"):
            subprocess.run(args,cwd=path,check=True,env=dict(os.environ,PYTHONPATH=str(root),RW_PASS=pass_name,PWD=str(path),RW_CACHE=str(int(reuse)),RW_SIZE=str(size),RW_SPP=str(spp),OPENBLAS_NUM_THREADS='1'))
        run('blender','-b',source.resolve(),'--python-exit-code','1','-P',backend/'import_scene.py')
        if work.get('kind')=='probes':
            if work['fresh']:
                run('g++','-std=c++17','-O3','-shared','-fPIC','-fopenmp',native/'radiance.cpp','-o',out/'radiance.so')
                run(sys.executable,'-m','compiler.lighting.field')
            merge(out,spec)
        stages={'encode':'compiler.lighting.encode','volume':'compiler.geometry.volume','field':'compiler.lighting.field','local_ggx':'compiler.lighting.local_ggx','local_maps':'compiler.lighting.local_maps'}
        if not reuse:
            static=work.get('kind')=='lights'
            for unit in (['radiance'] if static else ['radiance','sunlight']):
                run('g++','-std=c++17','-O3','-shared','-fPIC','-fopenmp',native/(unit+'.cpp'),'-o',out/(unit+'.so'))
            for stage in (['encode','field'] if static else ['encode','volume','field']):run(sys.executable,'-m',stages[stage])
            if has_page:
                blender=['blender','-b',source.resolve(),'--python-exit-code','1']
                for component in ['diffuse','panorama']:
                    run(*blender,'-P',backend/'local_bake.py',pass_name=component)
                run(*blender,'-P',backend/'emitters.py','-P',backend/'thickness.py')
                for stage in ['local_ggx','local_maps']:run(sys.executable,'-m',stages[stage])
        run(sys.executable,'-m','compiler.build',str(dest.parent))
        if not reuse and rig is None:
            data=dict(input=signature,spp=spp,size=size,files={name:hashlib.sha256((out/name).read_bytes()).hexdigest() for name in names})
            cache.mkdir(exist_ok=True)
            for name in names:shutil.copyfile(out/name,cache/name)
            (cache/'manifest.json').write_text(json.dumps(data,indent=2))
        (out/'scene.rw').replace(dest)
        print(dest,dest.stat().st_size,'bytes')
