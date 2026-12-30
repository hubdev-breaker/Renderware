"""Link verified immutable resources into the renderer input. No HTML or Blender dependencies."""
import json
from pathlib import Path

from assets.variants import check_frame, check_rig, link_instance, store_correction
from assets.geometry import join_geometry, split_geometry
from assets.lighting import join_lighting, split_lighting
from assets.materials import join_materials, split_materials
from assets.store import Store, atomic, digest, encode, image, put_image
from contracts.manifest import validate_presentation
from contracts.assets import FORMAT, VERSION, PROGRAMS

KEYS = {'format', 'version', 'title', 'navigation', 'views', 'placement', 'lighting', 'programs'}


def manifest(path):
    raw = json.loads(Path(path).read_bytes())
    if (not isinstance(raw, dict) or set(raw) - {'frame','variant','correction'} != KEYS or raw['format'] != FORMAT or
            type(raw['version']) != int or raw['version'] != VERSION):
        raise ValueError('Unsupported Renderware scene format')
    validate_presentation(raw)
    return raw


def write_scene(path, data, store):
    """Compile raw binary inputs only. Execution data cannot be relabelled as a fresh bake."""
    if 'assetVersion' in data:
        raise ValueError('Use export_scene for new views or recompile changed content')
    validate_presentation(data)
    entries, atlas = split_geometry(store, data)
    surface, bands = split_materials(store, data)
    placement = store.put('placement', dict(objects=entries, surface=surface,
                                             indexSize=data['indexSize'], render=data['render']))
    lighting = split_lighting(store, data, digest(placement), atlas, bands)
    programs = store.put('programs', dict(
        forLighting=digest(lighting), lut=put_image(store, data['lut']),
        sources={k:data[k] for k in PROGRAMS}))
    root = dict(format=FORMAT, version=VERSION, title=data['title'], navigation=data['navigation'],
                views=data['views'], placement=placement, lighting=lighting, programs=programs)
    atomic(path, encode(root) + b'\n')


def load_scene(path):
    root = manifest(path)
    store = Store(Path(path).parent)
    placement = store.read(root['placement'], 'placement')
    light = store.read(root['lighting'], 'lighting')
    programs = store.read(root['programs'], 'programs')
    if light['placement'] != digest(root['placement']):
        raise ValueError('Incompatible lighting. Rebuild transport for the current geometry and materials.')
    if programs['forLighting'] != digest(root['lighting']):
        raise ValueError('Shader bindings do not match the compiled illumination')
    surface = join_materials(store, placement['surface'], light['bands'])
    geometry = join_geometry(store, placement['objects'], light['atlas'],
                             placement['indexSize'], surface['materials'])
    data = dict(assetVersion=VERSION, title=root['title'], navigation=root['navigation'],
                views=root['views'], render=placement['render'], lut=image(store, programs['lut']),
                **surface, **geometry, **join_lighting(store, light),
                **{k:programs['sources'][k] for k in PROGRAMS})
    link_instance(store, root, data)
    return data


def export_scene(path, target, *, title=None, views=None, navigation=None, frame=None, rig=None, prepare=None):
    """Copy one scene with its transitive dependencies. Ignore unrelated objects."""
    path = Path(path)
    root = manifest(path)
    store = Store(path.parent)
    data = load_scene(path)
    if title is not None:
        root['title'] = data['title'] = title
        if 'variant' in data:
            data['variant']['scene'] = title
    if views is not None:
        root['views'] = views
    if navigation is not None:
        root['navigation'] = navigation
    validate_presentation(root)
    target = Path(target)
    if target.suffix != '.rw' or path.resolve() == target.resolve():
        raise ValueError('Choose a separate .rw file')
    dest = Store(target.parent)
    if frame is not None:
        root['frame'] = check_frame(frame)
    if rig is not None:
        data['variant'] = check_rig(store, root, data, rig)
        data.pop('correction', None)
        root.pop('variant', None)
        root.pop('correction', None)
    if prepare and 'variant' not in data:
        raise ValueError('A correction needs local edits')
    result = prepare(data) if prepare else None
    if result:
        root.pop('correction', None)
    store.closure(root, dest)
    if rig is not None:
        edits = {k:v for k,v in data['variant'].items() if k != 'scene'}
        root['variant'] = dest.put('variant', dict(lighting=root['lighting'], rig=edits))
    if result:
        root['correction'] = store_correction(dest, root['variant'], data['occluders'], result)
    atomic(target, encode(root) + b'\n')
