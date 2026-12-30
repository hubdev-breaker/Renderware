"""A compiled light field belongs to exactly one compatible placement and set of UVs."""
from assets.store import image, pack, put_image
from contracts.assets import LIGHT_MAPS


def split_lighting(store, data, placement, atlas, bands):
    volume = dict(data['occluders'])
    for k in ('blocks', 'masks'):
        volume[k] = [store.put('cells', s) for s in volume[k]]
    samples = volume['surfaces']
    volume['surfaces'] = dict(side=samples['side'], **{
        k: store.put('samples', samples[k]) for k in ('main', 'aux')})
    patches = {k: [[*box, store.put('patch', raw)] for *box, raw in values]
               for k, values in data['patches'].items()}
    return store.put('lighting', dict(
        placement=placement, atlas=atlas, bands=bands, parameters=data['lighting'],
        occlusion=store.put('volume', volume), patches=patches, pack=data['pack'],
        radianceMiB=data['radianceMiB'], maps={k:put_image(store, data[k]) for k in LIGHT_MAPS}))


def join_lighting(store, light):
    volume = store.read(light['occlusion'], 'volume')
    for k in ('blocks', 'masks'):
        if len(volume[k]) != len(light['atlas']):
            raise ValueError('Stale occluder table')
        volume[k] = [pack(store.read(ref, 'cells')) for ref in volume[k]]
    for k in ('main', 'aux'):
        samples = volume['surfaces']
        samples[k] = pack(store.read(samples[k], 'samples'))
    patches = {}
    for name, values in light['patches'].items():
        patches[name] = []
        for x, y, w, h, ref in values:
            pixels = store.read(ref, 'patch')
            if len(pixels) != w*h*3:
                raise ValueError('Bad patch size')
            patches[name].append([x, y, w, h, pack(pixels)])
    maps = {k:image(store, light['maps'][k]) for k in LIGHT_MAPS}
    return dict(lighting=light['parameters'], grid=volume['dim'], occluders=volume,
                pack=light['pack'], patches=patches, radianceMiB=light['radianceMiB'], **maps)
