"""Publish a linked scene into a portable file or a shared directory of immutable web parts."""
import argparse
import hashlib
import json
import re
import zlib
from pathlib import Path

from assets.store import atomic
from contracts.assets import LIGHT_MAPS
from distribution.bundle import player, with_extras


def package(src, dest, portable=False, inspector=True, manifest_path=None):
    name = src.stem
    if not re.fullmatch(r'[A-Za-z0-9_-]+', name):
        raise ValueError('Use a URL-safe scene filename')
    data = with_extras(src, manifest_path)
    folder = dest / 'parts'
    inline = []
    written = set()

    def store(s):
        if not s or len(s) < 32768:
            return s
        prefix, _, body = s.partition(',') if s.startswith('data:') else ('', '', s)
        if not re.fullmatch(r'[A-Za-z0-9+/]*={0,2}', body) or len(body) % 4:
            raise ValueError('Bad base64')
        parts = []
        for start in range(0, len(body), 4_000_000):
            value = body[start:start+4_000_000]
            raw = value.encode('ascii')
            filename = hashlib.sha256(raw).hexdigest() + '.js'
            if filename not in written:
                if portable:
                    inline.append('<script type="application/octet-stream" id="data-' + filename + '">' + value + '</script>')
                else:
                    path = folder / filename
                    code = b'document.currentScript.payload="' + raw + b'";\n'
                    if path.exists():
                        if path.read_bytes() != code:
                            raise ValueError('Corrupt web part ' + filename)
                    else:
                        atomic(path, code)
                written.add(filename)
            parts.append([filename, len(raw), zlib.adler32(raw)])
        return dict(prefix=prefix+',' if prefix else '',
                    bytes=len(body)//4*3-(len(body)-len(body.rstrip('='))), parts=parts)

    for k in ('mesh', 'index', 'lut', *LIGHT_MAPS, 'studio', 'surfaceData'):
        data[k] = store(data[k])
    if 'correction' in data:
        for k in ('atlas','patch'):
            data['correction'][k] = store(data['correction'][k])
    data['tiles'] = [store(v) for v in data['tiles']]
    data['refs'] = {k:store(v) for k,v in data['refs'].items()}
    data['folder'] = None if portable else 'parts/'
    manifest = json.dumps(data, separators=(',', ':'), allow_nan=False).replace('<', r'\u003c')
    html = player(inspector).replace('__ASSETS__', manifest)
    if portable:
        html = html.replace('<script>', '\n'.join(inline)+'\n<script>', 1)
    # Replacing only the entry at the end also keeps other scenes and open pages valid.
    atomic(dest / (name+'.html'), html.encode())
    print(name, len(written), len(manifest))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('destination', type=Path)
    p.add_argument('--portable', action='store_true')
    p.add_argument('--no-inspector', action='store_true')
    p.add_argument('--manifest', type=Path, help='Include original reference images and lab')
    args = p.parse_args()
    package(args.source, args.destination, args.portable, not args.no_inspector, args.manifest)
