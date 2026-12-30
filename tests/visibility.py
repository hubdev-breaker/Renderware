"""Pass the working directory from visibility.cjs to Blender after --.

Compare finite shadow rays against the triangles of both original Blender
files, including their modifiers. Opaque, single-hit visibility only.
"""
from pathlib import Path
import bpy,json,sys
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
work=Path(sys.argv[sys.argv.index('--')+1]).resolve()

sys.path.insert(0,str(root/"tests"))
from shadow_mesh import build

def counts(tree,rows,origin,cell):
    before=after=towards_light=towards_shadow=0
    for row in rows:
        start=origin+Vector(row[0:3])*cell+Vector(row[3:6])*.001
        end=origin+Vector(row[6:9])*cell
        ray=end-start
        hit=tree.ray_cast(start,ray.normalized(),max(0.,ray.length-.001))[2] is not None
        before+=row[9]!=hit
        after+=row[10]!=hit
        towards_light+=hit and not row[10]
        towards_shadow+=not hit and bool(row[10])
    return dict(rays=len(rows),errors320=before,errors321=after,
                leaked321=towards_light,blocked321=towards_shadow)

result=dict(method='1 in 13 front-facing receiver/emitter pairs, binary visibility, 1 mm endpoint offsets, opaque casting triangles')
for scene,src in [('Casa','atrium/scene.blend'),('Aurea','aurea/salon.blend')]:
    bpy.ops.wm.open_mainfile(filepath=str(root/'examples'/src))
    tree,n=build()
    data=json.loads((work/(scene+'.rays')).read_text())
    result[scene]=dict(triangles=n)
    for name,rows in zip(['original','movedLight'],data['data']):
        result[scene][name]=counts(tree,rows,Vector(data['origin']),data['cell'])
    # Independent check on every other area emitter, without moving it.
    held=[r for subset in data['data'][2:] for r in subset]
    result[scene]['otherLights']=counts(tree,held,Vector(data['origin']),data['cell'])
    print(scene,result[scene])
(root/'docs/gi/rays.json').write_text(json.dumps(result,indent=2)+'\n')
