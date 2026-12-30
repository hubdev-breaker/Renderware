"""Place a compiled scene or prepare a reusable local lighting correction."""
import argparse
import json
from pathlib import Path
import subprocess

from assets.scene import export_scene, manifest
from assets.store import encode


def prepare(data):
    fields = ('title', 'views', 'catalog', 'draws', 'lighting', 'occluders', 'variant')
    result = subprocess.run(['node', str(Path(__file__).with_name('solve.mjs'))],
                            input=encode({k:data[k] for k in fields}), stdout=subprocess.PIPE, check=True)
    if not result.stdout:
        return None
    header, payload = result.stdout.split(b'\n', 1)
    spec = json.loads(header)
    n = spec['length']
    return dict(lo=spec['lo'], size=spec['size'], rgb=payload[:n], patch=payload[n:])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('scene', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--origin', type=float, nargs=3, metavar=('X', 'Y', 'Z'))
    p.add_argument('--yaw', type=float, help='Rotate the full local frame around Z, in degrees')
    p.add_argument('--rig', type=Path, help='Replacement edits in original, local coordinates')
    p.add_argument('--live', action='store_true', help='Solve the supplied edits in the browser')
    args = p.parse_args()
    if args.live and not args.rig:
        p.error('--live requires --rig')
    if args.rig and args.rig.resolve() == args.output.resolve():
        p.error('Choose an output separate from the rig')
    frame = manifest(args.scene).get('frame', dict(origin=[0,0,0], yaw=0))
    if args.origin is not None:
        frame['origin'] = args.origin
    if args.yaw is not None:
        frame['yaw'] = args.yaw
    rig = json.loads(args.rig.read_bytes()) if args.rig else None
    if args.rig and not isinstance(rig, dict):
        p.error('Invalid rig')
    export_scene(args.scene, args.output, frame=frame, rig=rig,
                 prepare=prepare if args.rig and not args.live else None)
    result = manifest(args.output)
    print(args.output, result.get('correction', 'live' if 'variant' in result else 'rigid'))


if __name__ == '__main__':
    main()
