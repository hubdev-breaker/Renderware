"""Package the local, acyclic named ES modules as a single offline script."""
import base64
from assets.scene import load_scene
from contracts.assets import VERSION
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
IMPORT = re.compile(r"^import \{([\w, ]+)\} from '([^']+)';$", re.M)
EXPORT = re.compile(r"^export ((?:async )?function|const) (\w+)", re.M)


def modules(entry, root=ROOT):
    """Dependency-first traversal. Refuse missing symbols, cycles and unsupported syntax."""
    graph = {}
    visiting = set()

    def visit(path):
        if path in graph:
            return
        if path in visiting:
            raise ValueError(f'Circular import at {path}')
        visiting.add(path)
        source = (root / path).read_text()
        imports = []
        for symbols, specifier in IMPORT.findall(source):
            if not specifier.startswith('.') or not specifier.endswith('.mjs'):
                raise ValueError(f'Expected a local module in {path}')
            dependency = (root / path.parent / specifier).resolve().relative_to(root)
            visit(dependency)
            names = [key.strip() for key in symbols.split(',')]
            if set(names) - set(graph[dependency][1]):
                raise ValueError(f'Unresolved imports in {path} from {dependency}')
            imports.append((dependency, names))
        exports = [name for kind, name in EXPORT.findall(source)]
        code = EXPORT.sub(r'\1 \2', IMPORT.sub('', source)).strip()
        if re.search(r'^\s*(?:import|export)\b', code, re.M):
            raise ValueError(f'Unsupported module syntax in {path}')
        graph[path] = (imports, exports, code)
        visiting.remove(path)

    visit(Path(entry))
    return graph


def bundle(entry):
    graph = modules(entry)
    ids = {path: f'm{idx}' for idx, path in enumerate(graph)}
    lines = ['const boot=(()=>{']
    for path, (imports, exports, code) in graph.items():
        lines.append(f'// {path.as_posix()}\nconst {ids[path]}=(()=>{{')
        for dependency, keys in imports:
            lines.append('const {' + ','.join(keys) + '}=' + ids[dependency] + ';')
        lines.extend([code, 'return {' + ','.join(exports) + '}', '})();'])
    lines.append('return ' + ids[Path(entry)] + '.boot\n})();\nboot(assets);')
    return '\n'.join(lines)


def player(inspector=True):
    html = (ROOT / 'player/player.html').read_text()
    entry = 'player/inspect.mjs' if inspector else 'player/viewer.mjs'
    for tag, name in [('HUD', 'panel'), ('LAUNCHER', 'launcher')]:
        content = (ROOT / 'tools/inspector' / (name + '.html')).read_text().strip() if inspector else ''
        html = html.replace('__' + tag + '__', content)
    html = html.replace('__SETTINGS__', (ROOT / 'player/settings.html').read_text().strip())
    return html.replace('__BUNDLE__', bundle(entry))


def with_extras(source, manifest=None):
    """The comparison gallery and material lab belong only to a web release."""
    if source.suffix not in ('.rw','.json'):
        raise ValueError('Expected a compiled .rw or execution JSON')
    scene = load_scene(source) if source.suffix == '.rw' else json.loads(source.read_bytes())
    if scene.get('assetVersion') != VERSION:
        raise ValueError('Incompatible scene. Recompile from the source manifest.')
    images, studio = {}, None
    if manifest:
        spec = json.loads(manifest.read_text())
        if spec['title'] != scene['title'] or spec['views'] != scene['views']:
            raise ValueError('Gallery does not match the compiled scene')

        def read(path):
            return base64.b64encode((manifest.parent / path).read_bytes()).decode('ascii')

        for index, view in enumerate(spec['views']):
            if 'reference' in view:
                images[str(index)] = 'data:image/png;base64,' + read(view['reference'])
        lab = spec.get('resources', {}).get('lab.html')
        if lab:
            studio = read(lab)
    scene.update(refs=images, studio=studio)
    return scene


def publish(source, target, inspector=True, manifest=None):
    if source.resolve() == target.resolve() or target.suffix != '.html':
        raise ValueError('Choose a separate HTML output')
    payload = json.dumps(with_extras(source, manifest), separators=(',', ':'), allow_nan=False)
    html = player(inspector).replace('__ASSETS__', payload.replace('<', r'\u003c'))
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as tmp:
        staging = Path(tmp) / target.name
        staging.write_text(html)
        staging.replace(target)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scene', type=Path)
    parser.add_argument('target', type=Path)
    parser.add_argument('--no-inspector', action='store_true')
    parser.add_argument('--manifest', type=Path, help='Include original reference images and lab')
    args = parser.parse_args()
    publish(args.scene, args.target, not args.no_inspector, args.manifest)
