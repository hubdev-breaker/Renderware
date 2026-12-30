"""Renderware 3.24. Compile a .rw asset library or derive a JSON or HTML export."""
from pathlib import Path
import argparse,json,tempfile
from assets.scene import load_scene
from assets.store import atomic
from compiler.pipeline import compile_scene

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('manifest',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--rig',type=Path,help='Bake exported objects, lights and probe positions without replacing the original cache')
    p.add_argument('--selective',action='store_true',help='Rebuild only affected transport stages from a verified original cache, at cache resolution')
    p.add_argument('--cached',action='store_true')
    p.add_argument('--spp',type=int,default=24)
    p.add_argument('--size',type=int,choices=[256,512,1024,2048,4096],default=2048)
    p.add_argument('--data-only',action='store_true',help='Write the compiled scene as JSON, without web dependencies')
    p.add_argument('--no-inspector',action='store_true',help='Exclude all inspector code, markup and styles')
    a=p.parse_args()
    target=a.output.resolve()
    if target.suffix not in (('.json',) if a.data_only else ('.html','.rw')) or a.spp<1:
        p.error('Expected .json for --data-only, otherwise .rw or .html, and positive samples')
    if target.suffix!='.html' and a.no_inspector:p.error('Scene data contains no UI')
    def build(dest):
        compile_scene(a.manifest.resolve(),dest,a.cached,a.spp,a.size,a.rig,a.selective)
    if target in {a.manifest.resolve(),a.rig.resolve() if a.rig else None}:
        p.error('Output would overwrite input')
    if target.suffix=='.rw':
        build(target)
    else:
        target.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            data=Path(tmp)/'scene.rw'
            build(data)
            if a.data_only:
                atomic(target,json.dumps(load_scene(data),separators=(',',':'),allow_nan=False).encode())
            else:
                from distribution.bundle import publish
                publish(data,target,inspector=not a.no_inspector,manifest=a.manifest)
