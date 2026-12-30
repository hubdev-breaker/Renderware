"""List, validate or export individual resources without starting Blender."""
import argparse
import json
from pathlib import Path
from assets.scene import export_scene, load_scene, manifest
from assets.store import Store

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('scene', type=Path)
p.add_argument('--copy', type=Path, help='Output .rw or destination directory with --resource')
p.add_argument('--resource', help='Restrict listing or copy to a single typed identifier')
a = p.parse_args()
root = manifest(a.scene)
store = Store(a.scene.parent)
if a.resource:
    files = store.closure(a.resource, Store(a.copy) if a.copy else None)
else:
    if a.copy:
        export_scene(a.scene, a.copy)
    else:
        load_scene(a.scene)
    files = store.closure(root)
print(json.dumps(dict(objects=len(files), bytes=sum(files.values()), resources=files), indent=2))
