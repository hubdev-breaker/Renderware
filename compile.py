"""Renderware 3.19. One fresh workspace per invocation. Publish only a successful build."""
from pathlib import Path
import argparse, subprocess, tempfile, json, shutil, sys, os, hashlib

root=Path(__file__).resolve().parent
def validate(spec):
    import math
    def numeric(row,n):
        return isinstance(row,list) and len(row)==n and all(type(k) in (int,float) and math.isfinite(k) for k in row)
    def label(v):return isinstance(v,str) and bool(v.strip())
    if not isinstance(spec,dict) or not label(spec.get('source')):raise ValueError('Missing source')
    if not label(spec.get('title')) or not isinstance(spec.get('views'),list) or not spec.get('views'):raise ValueError('A title and at least one camera are required')
    for v in spec['views']:
        pose=v.get('pose')
        if not label(v.get('label')) or not (numeric(pose,5) or (numeric(pose,8) and pose[5]>0)):
            raise ValueError('Invalid camera')
    render=spec.get('render',{})
    if not isinstance(render,dict) or set(render)-{'reflectionPlane','detail','triplanar','finishes'}:raise ValueError('Unknown render option')
    if not numeric([render.get('reflectionPlane',0),render.get('detail',0)],2) or not 0<=render.get('detail',0)<=2:
        raise ValueError('Invalid surface parameters')
    projection=render.get('triplanar',{})
    if not isinstance(projection,dict) or any(not isinstance(k,str) or not k.isascii() or not k.isdecimal() or len(k)>3 or str(int(k))!=k or int(k)>255 or not numeric([v],1) or not 0<v<=100 for k,v in projection.items()):
        raise ValueError('Invalid triplanar scale')
    recipes=render.get('finishes',{})
    if not isinstance(recipes,dict) or any(not isinstance(k,str) or not k.isdecimal() or len(k)>3 or str(int(k))!=k or int(k)>255 or v not in ('grain','woven','mineral','pebble') for k,v in recipes.items()):
        raise ValueError('Invalid finish recipe')
    nav=spec.get('navigation',{})
    if not isinstance(nav,dict):raise ValueError('Invalid navigation')
    if 'bounds' in nav:
        bounds=nav['bounds']
        if not numeric(bounds,6) or any(a>=b for a,b in zip(bounds[::2],bounds[1::2])):
            raise ValueError('Invalid bounds')
    for kind in ('boxes','ceilings'):
        for row in nav.get(kind,[]):
            if not numeric(row,5) or row[0]>row[1] or row[2]>row[3] or (kind=='boxes' and row[4]<0):
                raise ValueError('Invalid navigation primitive')
    route=nav.get('route',[])
    if route and (len(route)<2 or any(not numeric(r,6) for r in route) or route[0][0]!=0 or
                any(a[0]>=b[0] for a,b in zip(route,route[1:]))):
        raise ValueError('Route must start at 0 and increase strictly')
    for gate in spec.get('portals',[]):
        if (not numeric(gate.get('edge'),2) or not isinstance(gate.get('group'),list)
            or not gate['group'] or not all(label(g) for g in gate['group'])):raise ValueError('Invalid portal')
    opts=spec.get('transport',{})
    if type(opts.get('unwrap',True))!=bool:raise ValueError('Invalid unwrap')
    if 'grid' in opts:
        g=opts['grid']
        if not numeric(g,2) or any(type(x)!=int or x<1 for x in g) or g[0]*g[1]>24:raise ValueError('Invalid grid')
    if not numeric([opts.get('height',.53)],1) or not 0<opts.get('height',.53)<1:raise ValueError('Invalid probe height')
    if 'localProbe' in opts and not numeric(opts['localProbe'],3):raise ValueError('Invalid local probe')
    if 'ambient' in opts and (not numeric(opts['ambient'],3) or min(opts['ambient'])<0):raise ValueError('Invalid radiance')

def fingerprint(src, config, folder=None):
    digest=hashlib.sha256(src.read_bytes())
    digest.update(json.dumps(config.get('transport',{}),sort_keys=True).encode())
    if 'local.json' in config.get('resources',{}):
        digest.update(((folder or src.parent)/config['resources']['local.json']).read_bytes())
    return digest.hexdigest()

def compile_scene(manifest,dest,reuse=False,spp=24,size=2048,rig=None,selective=False):
    spec=json.loads(manifest.read_text())
    validate(spec)
    if selective and rig is None:raise ValueError('--selective requires --rig')
    if rig is not None:
        if reuse:raise ValueError('A final lighting bake cannot reuse stale diffuse passes')
        sys.path.insert(0,str(root/'core'))
        from rig import read
        spec['visorRig']=read(rig,spec['title'])
        # Portal proofs depend on both occluders and target bounds.
        if spec['visorRig']['objects']:spec.pop('portals',None)
    source=manifest.parent/spec['source']
    if dest.resolve() in (source.resolve(),manifest.resolve()):raise ValueError('Output would overwrite input')
    signature=fingerprint(source,spec,manifest.parent)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        path=Path(tmp)
        shutil.copytree(root/'core',path,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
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
            from selective import plan,merge
            work=plan(out,spec['visorRig'])
            spec['work']=work
            reuse=work['kind'] in ('probes','unchanged')
            print('Selective',json.dumps(work),flush=True)
        for key,value in spec.get('resources',{}).items():
            if key not in ('local.json','lab.html'):raise ValueError(key)
            shutil.copyfile(manifest.parent/value,out/key)
        for i,view in enumerate(spec['views']):
            if 'reference' in view:
                shutil.copyfile(manifest.parent/view['reference'],out/f'ref{i}.png')
        (path/'scene.json').write_text(json.dumps(spec,allow_nan=False))
        def run(*args,pass_name="main"):
            subprocess.run(args,cwd=path,check=True,env=dict(os.environ,RW_PASS=pass_name,PWD=str(path),RW_CACHE=str(int(reuse)),RW_SIZE=str(size),RW_SPP=str(spp),OPENBLAS_NUM_THREADS='1'))
        run('blender','-b',source.resolve(),'--python-exit-code','1','-P',path/'import_scene.py')
        if work.get('kind')=='probes':
            if work['fresh']:
                run('g++','-std=c++17','-O3','-shared','-fPIC','-fopenmp','radiance.cpp','-o',out/'radiance.so')
                run(sys.executable,'field.py')
            merge(out,spec)
        if not reuse:
            static=work.get('kind')=='lights'
            for unit in (['radiance'] if static else ['radiance','sunlight']):
                run('g++','-std=c++17','-O3','-shared','-fPIC','-fopenmp',unit+'.cpp','-o',out/(unit+'.so'))
            for stage in (['encode','field'] if static else ['encode','volume','field']):run(sys.executable,stage+'.py')
            if has_page:
                blender=['blender','-b',source.resolve(),'--python-exit-code','1']
                for component in ['diffuse','panorama']:
                    run(*blender,'-P',path/'local_bake.py',pass_name=component)
                run(*blender,'-P',path/'emitters.py','-P',path/'thickness.py')
                for stage in ['local_ggx','local_maps']:run(sys.executable,stage+'.py')
        run(sys.executable,'build.py')
        if not reuse and rig is None:
            data=dict(input=signature,spp=spp,size=size,files={name:hashlib.sha256((out/name).read_bytes()).hexdigest() for name in names})
            cache.mkdir(exist_ok=True)
            for name in names:shutil.copyfile(out/name,cache/name)
            (cache/'manifest.json').write_text(json.dumps(data,indent=2))
        (out/'player.html').replace(dest)
        print(dest,dest.stat().st_size,'bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('manifest',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--rig',type=Path,help='Bake exported objects, lights and probe positions without replacing the original cache')
    p.add_argument('--selective',action='store_true',help='Rebuild only affected transport stages from a verified original cache, at cache resolution')
    p.add_argument('--cached',action='store_true')
    p.add_argument('--spp',type=int,default=24)
    p.add_argument('--size',type=int,choices=[256,512,1024,2048,4096],default=2048)
    a=p.parse_args()
    if a.output.suffix!='.html' or a.spp<1:p.error('Expected HTML output and positive sample count')
    compile_scene(a.manifest.resolve(),a.output.resolve(),a.cached,a.spp,a.size,a.rig,a.selective)
