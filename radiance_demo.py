"""Create a standalone PNG + descriptor + WebGL2 shader for an RGB8 probe array."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image
from radiance_atlas import compile_field

def export(src,dest,log_range):
    atlas,info=compile_field(src)
    if log_range<=0 or not np.isfinite(log_range):raise ValueError('Expected a positive log range')
    info['logRange']=log_range
    dest.mkdir(parents=True,exist_ok=True)
    Image.fromarray(atlas).save(dest/'atlas.png')
    (dest/'layout.json').write_text(json.dumps(info,indent=2))
    rects=','.join('vec4('+','.join(str(float(v)) for v in box)+')' for box in info['rects'])
    (dest/'lookup.glsl').write_text(f"""uniform highp sampler2D environmentMap;
const highp vec4 region[{len(info['rects'])}]=vec4[]({rects});
highp vec3 sampleRadiance(highp vec2 coord,int probeIndex,int band){{
  highp vec4 box=region[probeIndex*{src.shape[1]}+band];
  highp vec2 local=coord*box.zw;
  local.y=clamp(local.y,.5,box.w-.5);
  highp vec2 tc=(box.xy+local)/vec2({atlas.shape[1]}.0,{atlas.shape[0]}.0);
  return exp2(textureLod(environmentMap,tc,0.).rgb*{float(log_range)})/16.-.0625;
}}
""")
    print(info['direct_bytes'],'->',info['atlas_bytes'],'RGB8 bytes,',info['rect_bytes'],'rectangle bytes')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,help='uint8 .npy in P,B,H,W,3 order')
    parser.add_argument('--out',type=Path,default=Path('demo'))
    parser.add_argument('--log-range',default=8.,type=float)
    args=parser.parse_args()
    if args.input:src=np.load(args.input,allow_pickle=False)
    else:
        # Synthetic bands with different angular frequencies, including a sharp seam.
        v,u=np.mgrid[:48,:96]
        src=np.empty((3,4,48,96,3),'u1')
        for i,j in np.ndindex(3,4):
            d=np.cos(2*np.pi*(u/96.-i/3))*np.sin(np.pi*(v+.5)/48)
            lobe=np.maximum(0,d)**(256/4**j)
            src[i,j]=np.rint(38+lobe[...,None]*[142,117,84]).astype('u1')
    export(src,args.out,args.log_range)
