"""Materials point to texture identities. Table indices and reflection bands belong to the scene."""
from assets.store import image, pack, put_image
from contracts.assets import FINISHES, FINISH_SIDE, FINISH_SEED, FINISH_ALGORITHM, MATERIAL_MAPS


def recipe(name, pixels):
    return dict(name=name, algorithm=FINISH_ALGORITHM, seed=FINISH_SEED, side=FINISH_SIDE,
                pixels=pixels)


def remap(row, resolve):
    result = dict(row)
    for k in MATERIAL_MAPS:
        if k in row and row[k] != -1:
            result[k] = resolve(k, row[k])
    if 'principled' in row:
        result['principled'] = remap(row['principled'], resolve)
    return result


def split_materials(store, data):
    images = [put_image(store, value) for value in data['tiles']]
    raw = data['surfaceData']
    stride = 4 * FINISH_SIDE**2
    if len(raw) != stride * len(FINISHES):
        raise ValueError('Bad finish array')
    recipes = {}
    for i, name in enumerate(FINISHES):
        pixels = store.put('rgba8', raw[i*stride:(i+1)*stride])
        recipes[name] = store.put('recipe', recipe(name, pixels))
    tables, bands = {}, {}
    for table in ('main', 'local'):
        tables[table], bands[table] = [], []
        for row in data['materials'][table]:
            slots = {}
            def bind(k, index):
                if type(index) != int or not 0 <= index < len(images) or slots.setdefault(k, index) != index:
                    raise ValueError('Invalid material image reference')
                return images[index]
            # A constant Principled surface uses layer zero as a GPU placeholder.
            # Pin that slot in the layout without importing an unrelated image.
            source = dict(row)
            if (source.get('tile') == 0 and not any(source.get(k) for k in ('srgb','gamma','gain','height'))
                    and 'tile' not in source.get('principled', {}) and 'rmTile' not in source):
                slots['tile'] = source.pop('tile')
            value = remap(source, bind)
            bands[table].append(value.pop('band', None))
            if 'recipe' in value:
                value['recipe'] = recipes[value['recipe']]
            tables[table].append(dict(material=store.put('material', value), layers=slots))
    return dict(side=data['side'], images=images, recipes=recipes, tables=tables), bands


def join_materials(store, surface, bands):
    images = surface['images']
    recipes = surface['recipes']
    if set(recipes) != set(FINISHES) or not images:
        raise ValueError('Incomplete material library')
    layers = []
    for name in FINISHES:
        row = store.read(recipes[name], 'recipe')
        if row != recipe(name, row['pixels']):
            raise ValueError('Unsupported procedural recipe')
        pixels = store.read(row['pixels'], 'rgba8')
        if len(pixels) != 4 * FINISH_SIDE**2:
            raise ValueError('Incorrect recipe dimensions')
        layers.append(pixels)
    tables = {}
    for table in ('main', 'local'):
        rows = surface['tables'][table]
        if len(rows) != len(bands[table]) or len(rows) > 256 or (table == 'main' and not rows):
            raise ValueError('Inconsistent material table')
        tables[table] = []
        for item, band in zip(rows, bands[table]):
            def resolve(k, ref):
                index = item['layers'][k]
                if type(index) != int or not 0 <= index < len(images) or images[index] != ref:
                    raise ValueError('Stale texture binding')
                return index
            row = remap(store.read(item['material'], 'material'), resolve)
            if 'tile' not in row and 'tile' in item['layers']:
                if item['layers']['tile'] != 0:
                    raise ValueError('Invalid placeholder layer')
                row['tile'] = 0
            if band is not None:
                row['band'] = band
            if 'recipe' in row:
                desc = store.read(row['recipe'], 'recipe')
                if recipes.get(desc['name']) != row['recipe']:
                    raise ValueError('Stale recipe binding')
                row['recipe'] = desc['name']
            tables[table].append(row)
    return dict(materials=tables, side=surface['side'], tiles=[image(store, ref) for ref in images],
                surfaceData=pack(b''.join(layers)), surfaceLayout=[FINISH_SIDE, len(layers)])
