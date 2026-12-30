"""Executable import policy. Check sources, compiled entry graphs and adverse cases."""
import ast
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from distribution.bundle import modules

# Direct dependencies only. A module may also import siblings with the same owner.
JS = {
    'contracts': set(),
    'runtime/scene': {'contracts'},
    'runtime/lighting': {'contracts'},
    'runtime/resources': set(),
    'runtime/renderer/webgl2': {'contracts', 'runtime/resources'},
    'runtime/session.mjs': {'runtime/scene', 'runtime/lighting'},
    'runtime/camera.mjs': set(),
    'runtime/engine.mjs': {'runtime/session.mjs', 'runtime/renderer/webgl2', 'runtime/resources'},
    'tools/inspector': {'contracts'},
    'tools/variants': {'runtime/scene','runtime/lighting'},
    'player': {'contracts', 'runtime/engine.mjs', 'runtime/camera.mjs', 'runtime/resources'},
    'player/inspect.mjs': {'player', 'tools/inspector'},
}
PYTHON = {
    'contracts': set(),
    'assets': {'contracts'},
    'tools/variants': {'assets'},
    'compiler/blender': {'compiler/materials', 'assets', 'contracts'},
    'compiler/materials': {'contracts'},
    'compiler/geometry': set(),
    'compiler/lighting': {'compiler/materials'},
    'compiler/shader.py': {'compiler/materials'},
    'compiler/build.py': {'assets', 'compiler/shader.py', 'compiler/geometry', 'compiler/materials', 'compiler/lighting'},
    'compiler/pipeline.py': {'contracts', 'compiler/lighting'},
    'compiler': set(),
    'distribution': {'assets', 'contracts'},
    'compile.py': {'assets', 'compiler/pipeline.py', 'distribution'},
}


def owner(path, rules):
    name = path.as_posix()
    if name in rules:
        return name
    parent = path.parent.as_posix()
    if parent not in rules:
        raise AssertionError(f'No owner for {path}')
    return parent


def edge(path, dep, rules):
    a, b = owner(path, rules), owner(dep, rules)
    if (path, dep) == (Path('runtime/lighting/correction.mjs'), Path('runtime/resources/binary.mjs')):
        return
    if a != b and b not in rules[a]:
        raise AssertionError(f'{path} must not depend on {dep}')


def check_panel_markup(markup):
    # Keep executable code in the inspected module graph, including event handlers.
    assert not re.search(r'<\s*script\b|\son\w+\s*=|javascript\s*:', markup, re.I)


def check_source(path, code):
    code = re.sub(r"^\s*//.*$", "", code, flags=re.M)
    place = owner(path, JS)
    banned = [r'\bimport\s*\(', r'\beval\s*\(', r'\brequire\s*\(']
    if place != 'runtime/renderer/webgl2':
        banned += [r'\bgl\s*\.', r'\b(?:uniform\w*|drawElements|readPixels|texImage\w*)\s*\(']
    if place.startswith(('contracts', 'runtime')):
        banned += [r'\b(?:document|window|innerWidth|innerHeight|localStorage|HTMLElement|requestAnimationFrame|createInspector)\b']
    if place.startswith('runtime'):
        banned += [r'\bdelete\s+(?:assets|data)\b', r'\b(?:assets|data)\.\w+\s*=(?!=)']
    if place == 'runtime/renderer/webgl2':
        banned += [r'\b(?:fetch|Worker|document|localStorage|scene\.commit)\b']
    if place == 'tools/inspector':
        banned += [r'\b(?:canvas|Worker|WebGL\w*|createTransport|createScene|createEngine|transportSolver|transforms|occluders|Float32Array|shaderSource|binary)\b',
                   r'\b(?:api|scene)\.(?:gl|engine|renderer|backend|lighting|worker)\b',
                   r'\bdocument\.(?:getElementById|querySelector\w*)\s*\(',
                   r'\b(?:fetch|WebSocket|XMLHttpRequest)\s*\(',
                   r'\b(?:assets|lighting)\.', r'\b(?:q|selected\(\))\.\w+\s*=(?!=)', r'\.getContext\(']
        ui = ROOT/'tools/inspector'
        markup = (ui/'panel.html').read_text() + (ui/'launcher.html').read_text()
        check_panel_markup(markup)
        ids = set(re.findall(r' id="([^"]+)"', markup))
        used = set(re.findall(r"""el\(['"]([A-Za-z0-9]+)['"]\)""", code))
        assert used <= ids, (path, 'foreign control', used - ids)
    for pattern in banned:
        found = re.search(pattern, code)
        if found:
            raise AssertionError(f'{path} forbidden operation {found.group()}')


def check_js():
    graph = {}
    for entry in ['player/viewer.mjs', 'player/inspect.mjs']:
        part = modules(entry)
        if entry.endswith('viewer.mjs'):
            assert not any(p.parts[0] == 'tools' for p in part)
        assert not any(p.parts[:2] == ('tools','variants') for p in part)
        graph.update(part)
    offline = modules('tools/variants/solve.mjs')
    assert not any(p.parts[0]=='player' or p.parts[:2] in (('tools','inspector'),('runtime','renderer'))
                   for p in offline)
    graph.update(offline)
    actual = {p.relative_to(ROOT) for d in ['runtime','contracts','player','tools']
              for p in (ROOT/d).rglob('*.mjs')}
    assert actual == set(graph), ('Unreachable module', actual ^ set(graph))
    for path, (deps, exports, code) in graph.items():
        check_source(path, code)
        for dep, keys in deps:
            edge(path, dep, JS)
            if owner(path, JS) == 'tools/inspector' and dep.parts[0] == 'contracts':
                assert dep.name == 'math.mjs'
    return len(graph), sum(len(x[0]) for x in graph.values())


def check_python():
    files = {p.relative_to(ROOT) for d in ['compiler','contracts','distribution','assets','tools/variants']
             for p in (ROOT/d).rglob('*.py')} | {Path('compile.py')}
    deps = {p: set() for p in files}
    for path in files:
        src = (ROOT/path).read_text()
        scope = owner(path, PYTHON)
        if scope == 'assets':
            assert not re.search(r'\b(?:bpy|document|WebGL\w*|inspector|runtime|player|distribution|subprocess)\b', src), path
        if scope.startswith('compiler'):
            assert not re.search(r'\bbase64\b', src), path
            assert not re.search(r'\.html\b|\b(?:document|inspector|player|distribution|visorRig)\b', src), path
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.ImportFrom):
                assert not node.level, path
                names = [node.module]
                names.extend(node.module + '.' + n.name for n in node.names)
            elif isinstance(node, ast.Import):
                names = [n.name for n in node.names]
            else:
                continue
            for name in names:
                prefix = name.split('.')[0]
                if prefix in {'bpy','mathutils'}:
                    assert scope == 'compiler/blender', path
                if prefix in {'runtime','player','tools','examples','tests','core'}:
                    raise AssertionError((path, name))
                if prefix not in {'compiler','compile','contracts','distribution','assets'}:
                    continue
                dep = Path(name.replace('.', '/') + '.py')
                if dep not in files:
                    dep = dep.with_suffix('')/'__init__.py'
                    if dep not in files:
                        continue
                edge(path, dep, PYTHON)
                deps[path].add(dep)
    done = set()

    def visit(path, stack):
        if path in stack:
            raise AssertionError(('Python cycle', path, stack))
        if path in done:
            return
        for child in deps[path]:
            visit(child, stack | {path})
        done.add(path)

    for path in deps:
        visit(path, set())
    return len(deps), sum(map(len, deps.values()))


def challenge():
    count = 0

    def must_fail(fn, *args):
        nonlocal count
        try:
            fn(*args)
        except (AssertionError, ValueError):
            count += 1
            return
        raise AssertionError(f'Policy did not reject {fn.__name__} fixture {args}')

    panel = Path('tools/inspector/panel.mjs')
    offline = Path('tools/variants/solve.mjs')
    must_fail(edge, offline, panel, JS)
    must_fail(edge, Path('runtime/scene/frame.mjs'), offline, JS)
    must_fail(edge, offline, Path('runtime/renderer/webgl2/renderer.mjs'), JS)
    must_fail(edge, Path('tools/variants/__main__.py'), Path('compiler/pipeline.py'), PYTHON)
    for dep in ['runtime/scene/state.mjs', 'runtime/renderer/webgl2/renderer.mjs', 'runtime/engine.mjs']:
        must_fail(edge, panel, Path(dep), JS)
    for text in ['gl.readPixels()', 'new Worker(url)', 'selected().p = v', 'assets.draws', 'import("./x")', 'el("views")', 'api.canvas']:
        must_fail(check_source, panel, text)
    for text in ['api.renderer.render()', 'scene.lighting.schedule()', 'document.querySelector("#scene")', 'fetch("scene.json")']:
        must_fail(check_source, panel, text)
    for html in ['<script src="scene.js"></script>', '<button onclick="run()">', '<a href="javascript:draw()">']:
        must_fail(check_panel_markup, html)
    must_fail(edge, Path('runtime/scene/state.mjs'), panel, JS)
    must_fail(edge, Path('runtime/lighting/state.mjs'), Path('runtime/renderer/webgl2/renderer.mjs'), JS)
    must_fail(edge, Path('contracts/manifest.py'), Path('compiler/pipeline.py'), PYTHON)
    must_fail(check_source, Path('runtime/lighting/state.mjs'), 'document.getElementById("x")')
    must_fail(edge, Path('compiler/build.py'), Path('distribution/bundle.py'), PYTHON)
    for a, b in [('assets/scene.py','compiler/pipeline.py'), ('assets/store.py','distribution/bundle.py'),
                 ('contracts/assets.py','assets/store.py'), ('distribution/web_package.py','compiler/build.py'),
                 ('compiler/lighting/field.py','assets/store.py')]:
        must_fail(edge, Path(a), Path(b), PYTHON)
    for text in ['delete assets.mesh', 'data.tiles = []', 'fetch("map.png")', 'scene.commit()']:
        must_fail(check_source, Path('runtime/renderer/webgl2/geometry.mjs'), text)
    with TemporaryDirectory() as temp:
        root = Path(temp)
        (root/'a.mjs').write_text("import {b} from './b.mjs';\nexport const a=1;")
        for example in ["import {a} from './a.mjs';\nexport const b=a;", "export const typo=1;"]:
            (root/'b.mjs').write_text(example)
            must_fail(modules, 'a.mjs', root)
    return count


if __name__ == '__main__':
    assert not (ROOT/'core').exists(), 'Retired sources still present'
    print('JS modules / edges', check_js())
    print('Python modules / edges', check_python())
    print(f'PASS: owner boundaries, viewer graph, cycles, {challenge()} injected violations')
