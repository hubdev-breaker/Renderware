from pathlib import Path
import base64,json
def build(out):
    src=out if (out/'surfaces.json').exists() else Path('studio')
    items=json.loads((src/'surfaces.json').read_text())
    assets=dict(items=items,vertex=Path('studio.vert').read_text(),
                fragment=Path('studio.frag').read_text().replace('// SURFACE',Path('surface.glsl').read_text()),
                refs=['data:image/png;base64,'+base64.b64encode((src/f'studio-{i}.png').read_bytes()).decode() for i in range(len(items))])
    raw=Path('studio.html').read_text().replace('__STUDIO__',json.dumps(assets))
    (out/'Materiais.html').write_text(raw)
    return base64.b64encode(raw.encode()).decode()
if __name__=='__main__':build(Path('out'))
