"""Reuse individual compiled resources in a new Blender project. No lightmap is carried over."""
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np

from assets.geometry import read_geometry
from assets.materials import recipe
from contracts.assets import FINISH_SIDE


def mesh(store, identifier, name, materials):
    """Create an unlinked object. The caller chooses its collection, transform and bake."""
    v, triangles = read_geometry(store, identifier)
    if len(materials) != int(v[:, -1].max()) + 1 or any(m is None for m in materials):
        raise ValueError('Assign exactly one material per local slot')
    values = v[:, :32].copy().view('<f4')
    indices = triangles.ravel().astype('i4')
    data = bpy.data.meshes.new(name)
    data.from_pydata(values[:, :3].tolist(), [], triangles.tolist())
    data.update()
    for mat in materials:
        data.materials.append(mat)
    data.polygons.foreach_set('material_index', v[triangles[:, 0], -1].astype('i4'))
    uv = data.uv_layers.new(name='Detail')
    uv.data.foreach_set('uv', values[indices, 6:8].ravel())
    color = np.ones((len(v), 4), dtype='f')
    color[:, :3] = (v[:, 32:35].astype('f')/255)**2
    data.color_attributes.new(name='Base', type='FLOAT_COLOR', domain='POINT').data.foreach_set('color', color.ravel())
    data.polygons.foreach_set('use_smooth', np.ones(len(triangles), dtype=bool))
    data.normals_split_custom_set_from_vertices(values[:, 3:6].tolist())
    data.update()
    return bpy.data.objects.new(name, data)


def apply_finish(store, identifier, mat):
    row = store.read(identifier, 'recipe')
    if row != recipe(row['name'], row['pixels']):
        raise ValueError('Unsupported finish revision')
    if len(store.read(row['pixels'], 'rgba8')) != 4 * FINISH_SIDE**2:
        raise ValueError('Invalid finish map')
    mat['rw_finish'] = row['name']


def material(store, identifier, name):
    """Recreate representable Principled or packed PBR inputs. Never guess an authored shader."""
    row = store.read(identifier, 'material')
    q = row.get('principled')
    packed = 'rmTile' in row and 'normalTile' in row
    if not q and not packed and not row.get('emission'):
        raise ValueError('Custom surface. Supply a Blender material or the authored graph.')
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bs = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    if row.get('emission'):
        em = nodes.new('ShaderNodeEmission')
        em.inputs[0].default_value = (*row['emission'], 1)
        em.inputs[1].default_value = row['emit']
        links.new(em.outputs[0], output.inputs['Surface'])
        return mat

    def texture(ref, srgb=False):
        raw = store.read(ref, ('png', 'jpeg'))
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/('image.' + ref.split(':')[0])
            path.write_bytes(raw)
            image = bpy.data.images.load(str(path), check_existing=False)
            image.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
            image.pack()
        node = nodes.new('ShaderNodeTexImage')
        node.image = image
        return node.outputs['Color']

    if packed:
        links.new(texture(row['tile'], row.get('srgb')), bs.inputs['Base Color'])
        rm = nodes.new('ShaderNodeSeparateColor')
        links.new(texture(row['rmTile']), rm.inputs[0])
        links.new(rm.outputs['Green'], bs.inputs['Roughness'])
        links.new(rm.outputs['Blue'], bs.inputs['Metallic'])
        normal = nodes.new('ShaderNodeNormalMap')
        links.new(texture(row['normalTile']), normal.inputs['Color'])
        links.new(normal.outputs[0], bs.inputs['Normal'])
        return mat

    for key, socket in [('rough','Roughness'),('metal','Metallic'),('ior','IOR'),('coat','Coat Weight'),
                        ('coatRough','Coat Roughness'),('coatIOR','Coat IOR'),('anisotropy','Anisotropic'),
                        ('rotation','Anisotropic Rotation'),('transmission','Transmission Weight'),
                        ('subsurface','Subsurface Weight')]:
        if key in q:
            bs.inputs[socket].default_value = q[key]
    if 'radius' in q:
        bs.inputs['Subsurface Scale'].default_value = 1
        bs.inputs['Subsurface Radius'].default_value = q['radius']
    if any(q.get('absorption', [])):
        volume = nodes.new('ShaderNodeVolumeAbsorption')
        density = max(q['absorption'])
        volume.inputs['Density'].default_value = density
        volume.inputs['Color'].default_value = (*(1-x/density for x in q['absorption']), 1)
        links.new(volume.outputs[0], output.inputs['Volume'])
    if 'tile' in q:
        color = texture(q['tile'], q.get('srgb'))
        links.new(color, bs.inputs['Base Color'])
        if q.get('height'):
            bump = nodes.new('ShaderNodeBump')
            bump.inputs['Strength'].default_value = 1
            bump.inputs['Distance'].default_value = q['height']
            links.new(color, bump.inputs['Height'])
            links.new(bump.outputs[0], bs.inputs['Normal'])
    else:
        bs.inputs['Base Color'].default_value = (*q['color'], 1)
    if 'surfaceDetail' in row:
        mat['surfaceDetail'] = row['surfaceDetail']
    if 'recipe' in row:
        apply_finish(store, row['recipe'], mat)
    return mat
