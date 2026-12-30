"""Version 1. Changing a binary layout or interpretation requires a new version."""
FORMAT = 'renderware.scene'
VERSION = 1
VERTEX_BYTES = 36  # xyz, normal, detail UV, RGB8, local slot
GPU_VERTEX_BYTES = 44  # Atlas UV inserted after normal, slot remapped at link time
FINISHES = ('grain', 'pebble', 'mineral', 'woven')
FINISH_SIDE = 256
FINISH_SEED = 315
FINISH_ALGORITHM = 'periodic-v1'
PROGRAMS = ('vs', 'fs', 'compactFS', 'adaptiveFS', 'combinedFS', 'localFS', 'profiles')
LIGHT_MAPS = ('distance', 'field', 'sun', 'sunSmall', 'compactSun', 'compactSmall',
              'mapSmall', 'map', 'direct', 'indirect', 'radiance', 'localMap')
MATERIAL_MAPS = ('tile', 'normalTile', 'rmTile')
BINARY = {'vertices', 'indices', 'uv', 'png', 'jpeg', 'rgba8', 'samples', 'cells', 'patch', 'delta'}
RECORDS = {'geometry', 'material', 'recipe', 'lighting', 'programs', 'volume', 'placement', 'variant', 'correction'}
