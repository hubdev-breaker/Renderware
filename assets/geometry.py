"""Object-local indices and slots. Compiled positions are in metres in the source world."""
import numpy as np

from assets.store import pack
from contracts.assets import GPU_VERTEX_BYTES, VERTEX_BYTES


def split_geometry(store, data):
    width = data['indexSize']
    vertices = np.frombuffer(data['mesh'], 'u1').reshape(-1, GPU_VERTEX_BYTES)
    indices = np.frombuffer(data['index'], '<u%d' % width)
    entries = [None] * len(data['draws'])
    atlas = [None] * len(entries)
    start = cursor = 0
    for order, i in enumerate(sorted(range(len(entries)), key=lambda i: data['draws'][i][0])):
        offset, n, *bounds, gate, base = data['draws'][i]
        if cursor * width != offset or n <= 0 or n % 3:
            raise ValueError('Not a contiguous triangle stream')
        faces = indices[cursor:cursor+n].astype('i8') + base
        if faces.min() != start or faces.max() >= len(vertices):
            raise ValueError('Expected a separate vertex range per object')
        end = int(faces.max()) + 1
        v = vertices[start:end]
        # The page, global material IDs and lightmap coordinates are instance data.
        palette, slots = np.unique(v[:, 43], return_inverse=True)
        local = np.concatenate([v[:, :24], v[:, 32:]], axis=1)
        local[:, -1] = slots.reshape(-1)
        fmt = 2 if len(v) <= 65535 else 4
        geom = dict(count=len(v), triangles=n//3, slots=len(palette), indexSize=fmt,
                    vertices=store.put('vertices', local.tobytes()),
                    indices=store.put('indices', (faces-start).astype('<u%d' % fmt).tobytes()))
        atlas[i] = store.put('uv', v[:, 24:32].tobytes())
        entries[i] = dict(geometry=store.put('geometry', geom), order=order, base=base,
                          bounds=bounds, gate=gate, bindings=palette.tolist(), info=data['catalog'][i])
        cursor += n
        start = end
    if cursor != len(indices) or start != len(vertices):
        raise ValueError('Orphan geometry bytes')
    return entries, atlas


def read_geometry(store, ref):
    obj = store.read(ref, 'geometry')
    size = obj['indexSize']
    if size not in (2, 4):
        raise ValueError('Invalid index width')
    v = np.frombuffer(store.read(obj['vertices'], 'vertices'), 'u1').reshape(-1, VERTEX_BYTES)
    f = np.frombuffer(store.read(obj['indices'], 'indices'), '<u%d' % size).reshape(-1, 3)
    if not len(v) or len(v) != obj['count'] or not len(f) or len(f) != obj['triangles'] or f.max() >= len(v):
        raise ValueError('Geometry size or index out of range')
    if not np.isfinite(v[:, :32].copy().view('<f4')).all():
        raise ValueError('Non-finite geometry')
    slots = v[f, -1]
    if np.any(slots != slots[:, :1]) or set(np.unique(v[:, -1])) != set(range(obj['slots'])):
        raise ValueError('Invalid material partition')
    return v, f


def join_geometry(store, entries, atlas, width, materials):
    if width not in (2, 4) or not entries or len(atlas) != len(entries):
        raise ValueError('Bad placement or atlas')
    order = [row['order'] for row in entries]
    if sorted(order) != list(range(len(entries))):
        raise ValueError('Expected a permutation of the draws')
    vertices, indices = bytearray(), bytearray()
    draws = [None] * len(entries)
    for i in sorted(range(len(entries)), key=order.__getitem__):
        row = entries[i]
        v, f = read_geometry(store, row['geometry'])
        uv = np.frombuffer(store.read(atlas[i], 'uv'), 'u1').reshape(-1, 8)
        if len(uv) != len(v) or not np.isfinite(uv.view('<f4')).all():
            raise ValueError('Incompatible atlas')
        gate, base, palette = row['gate'], row['base'], row['bindings']
        table = materials['local' if gate == 'local' else 'main']
        if (len(palette) != int(v[:, -1].max()) + 1 or
                any(type(k) != int or not 0 <= k < len(table) for k in palette) or
                {str(k) for k in palette} != set(row['info']['slots'])):
            raise ValueError('Unbound material slot')
        page = f.astype('i8') + (len(vertices)//GPU_VERTEX_BYTES - base)
        if page.min() < 0 or page.max() >= 2**(8*width) - 1:
            raise ValueError('Incompatible index page')
        a = np.concatenate([v[:, :24], uv, v[:, 24:]], axis=1)
        a[:, -1] = np.asarray(palette, 'u1')[v[:, -1]]
        draws[i] = [len(indices), f.size, *row['bounds'], gate, base]
        vertices.extend(a.tobytes())
        indices.extend(page.astype('<u%d' % width).tobytes())
    return dict(mesh=pack(vertices), index=pack(indices), indexSize=width, draws=draws,
                catalog=[entry['info'] for entry in entries])
