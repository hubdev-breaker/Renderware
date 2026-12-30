"""Typed content addressing. All paths are derived here, never supplied by an asset."""
import base64
import hashlib
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

from contracts.assets import BINARY, RECORDS, VERSION


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def pack(value):
    return base64.b64encode(value).decode('ascii')


def atomic(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(data)
            f.close()
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def key(kind, raw):
    h = hashlib.sha256(f'rw/{VERSION}/{kind}\0'.encode())
    h.update(raw)
    return kind + ':' + h.hexdigest()


def references(value):
    if isinstance(value, dict):
        for child in value.values():
            yield from references(child)
    elif isinstance(value, list):
        for child in value:
            yield from references(child)
    elif isinstance(value, str) and re.fullmatch('[a-z0-9]+:[0-9a-f]{64}', value):
        yield value


class Store:
    def __init__(self, root):
        self.root = Path(root).resolve() / 'objects'

    def path(self, ref):
        if not isinstance(ref, str) or not re.fullmatch('[a-z0-9]+:[0-9a-f]{64}', ref):
            raise ValueError('Malformed resource identifier')
        kind, sha = ref.split(':')
        if kind not in BINARY | RECORDS:
            raise ValueError('Unknown resource type ' + kind)
        dest = self.root / sha[:2] / (sha + '.' + kind)
        if dest.is_symlink() or dest.parent.is_symlink() or self.root.is_symlink():
            raise ValueError('Unexpected link in resource store')
        return dest

    def put(self, kind, data):
        raw = encode(data) if kind in RECORDS else data
        ref = key(kind, raw)
        path = self.path(ref)
        if path.exists():
            self.read(ref, kind)
        else:
            atomic(path, raw)
        return ref

    def read(self, ref, expected):
        path = self.path(ref)
        kind = path.suffix[1:]
        if kind not in ((expected,) if isinstance(expected, str) else expected):
            raise ValueError(f'Expected {expected}, found {kind}')
        raw = path.read_bytes()
        if key(kind, raw) != ref:
            raise ValueError('Damaged resource ' + ref)
        if kind in RECORDS:
            value = json.loads(raw)
            if not isinstance(value, dict) or encode(value) != raw:
                raise ValueError('Invalid resource record')
            return value
        return raw

    def closure(self, root, target=None):
        """Validate or copy exactly the reachable objects of a resource or a scene."""
        seen = {}
        def visit(ref):
            if ref in seen:
                return
            path = self.path(ref)
            kind = path.suffix[1:]
            data = self.read(ref, kind)
            seen[ref] = path.stat().st_size
            for child in references(data):
                visit(child)
            if target is not None and self.root != target.root and target.put(kind, data) != ref:
                raise ValueError('Resource changed while copying')
        if isinstance(root, str):
            visit(root)
        else:
            for ref in references(root):
                visit(ref)
        return seen


def put_image(store, value):
    if value is None:
        return None
    kind, raw = value
    if kind not in ('png', 'jpeg'):
        raise ValueError('Invalid texture type')
    return store.put(kind, raw)


def image(store, ref):
    if ref is None:
        return None
    raw = store.read(ref, ('png', 'jpeg'))
    return 'data:image/' + ref.split(':')[0] + ';base64,' + pack(raw)
