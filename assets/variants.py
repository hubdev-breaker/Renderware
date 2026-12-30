"""Rigid instances and verified, local edits of an immutable lighting resource."""
import math
import numpy as np
from assets.geometry import read_geometry
from assets.store import pack
from contracts.rig import validate


def check_frame(frame):
    if not isinstance(frame, dict) or set(frame) != {'origin', 'yaw'}:
        raise ValueError('Expected an origin and a Z rotation in degrees')
    p = frame['origin']
    if (not isinstance(p, list) or len(p) != 3 or
            not all(type(v) in (float, int) and math.isfinite(v) and abs(v) <= 1e9
                    for v in [*p, frame['yaw']])):
        raise ValueError('Invalid lighting frame')
    return dict(origin=[float(v) for v in p], yaw=float(frame['yaw']))


def _inside(store, entry, row, volume):
    # Check actual vertices, not the bounding sphere (it can pierce the floor).
    vertices, _ = read_geometry(store, entry['geometry'])
    xyz = vertices[:, :12].copy().view('<f4')
    x, y, z = np.radians(row['rotation'])
    a, b, c, d, e, f = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    basis = np.array([[e*c, f*c, -d], [e*d*b-f*a, f*d*b+e*a, c*b],
                      [e*d*a+f*b, f*d*a-e*b, c*a]])
    pos = ((xyz-entry['bounds'][:3])*row['scale']) @ basis + row['p']
    cells = (pos-volume['origin']) / volume['cell']
    if np.any(cells < 0) or np.any(cells >= volume['dim']):
        raise ValueError('Movement leaves the lighting volume. Recompile the scene.')


def check_rig(store, root, data, rig):
    rig = validate(rig, root['title'])
    lights = data['lighting']
    for group, count in [('lights', len(lights['area'])),
                         ('probes', lights.get('customCount', len(lights['probes'])))]:
        seen = set()
        for row in rig[group]:
            i = row.get('source')
            if type(i) != int or not -1 <= i < count or i in seen:
                raise ValueError('Invalid or repeated source in ' + group)
            if i >= 0:
                seen.add(i)
    objects = store.read(root['placement'], 'placement')['objects']
    active = []
    for row in rig['objects']:
        match = [item for item in objects if item['info']['label'] == row['name']]
        if len(match) != 1 or math.dist(row['pivot'], match[0]['bounds'][:3]) > .002:
            raise ValueError('Unknown object or stale pivot')
        if not row.get('hidden'):
            if (row['p'] == match[0]['bounds'][:3] and row['scale'] == [1]*3
                    and row['rotation'] == [0]*3):
                continue
            _inside(store, match[0], row, data['occluders'])
        active.append(row)
    return dict(version=2, scene=root['title'], lights=rig['lights'], probes=rig['probes'], objects=active)


def _patch_size(lo, size, dim):
    if lo is None and size is None:
        return 0
    if not all(isinstance(v, list) and len(v) == 3 for v in [lo, size]) or not all(
            type(a) == type(b) == int and 0 <= a < a+b <= n for a,b,n in zip(lo, size, dim)):
        raise ValueError('Correction exceeds lighting grid')
    return 2 * math.prod(size)


def store_correction(store, variant, volume, result):
    """Store only nonzero float32 channels, without quantising the corrections."""
    side = volume['surfaces']['side']
    values = np.frombuffer(result['rgb'], '<f4')
    if len(values) != 16*side*side or not np.isfinite(values).all():
        raise ValueError('Invalid correction atlas')
    used = values.view('<u4') != 0
    raw = np.packbits(used, bitorder='little').tobytes() + values[used].tobytes()
    lo, size, patch = result['lo'], result['size'], result['patch']
    if len(patch) != _patch_size(lo, size, volume['dim']):
        raise ValueError('Invalid correction size')
    return store.put('correction', dict(version=1, variant=variant, atlas=store.put('delta', raw),
                                       lo=lo, size=size, patch=store.put('cells', patch) if patch else None))


def link_instance(store, root, data):
    if 'frame' in root:
        data['frame'] = check_frame(root['frame'])
    if 'variant' not in root:
        if 'correction' in root:
            raise ValueError('Orphan lighting correction')
        return
    item = store.read(root['variant'], 'variant')
    if item['lighting'] != root['lighting']:
        raise ValueError('Variant requires its original lighting resource')
    data['variant'] = check_rig(store, root, data, dict(item['rig'], scene=root['title']))
    if 'correction' not in root:
        return
    record = store.read(root['correction'], 'correction')
    if record['variant'] != root['variant'] or record['version'] != 1:
        raise ValueError('Incompatible correction')
    volume = data['occluders']
    side = volume['surfaces']['side']
    bits = 2*side*side
    raw = store.read(record['atlas'], 'delta')
    count = np.unpackbits(np.frombuffer(raw[:bits], 'u1')).sum().item()
    if len(raw) != bits + 4*count or not np.isfinite(np.frombuffer(raw[bits:], '<f4')).all():
        raise ValueError('Invalid sparse lighting atlas')
    lo, size = record['lo'], record['size']
    patch = store.read(record['patch'], 'cells') if record['patch'] is not None else b''
    if len(patch) != _patch_size(lo, size, volume['dim']):
        raise ValueError('Invalid occlusion patch')
    data['correction'] = dict(atlas=pack(raw), patch=pack(patch), lo=lo, size=size)
