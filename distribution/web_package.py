"""Split large data URLs and geometry at base64 boundaries for the web player."""
from pathlib import Path
import argparse,json,zlib,re
from distribution.bundle import player,with_extras

def package(src,dest,portable=False,inspector=True,manifest_path=None):
    name=src.stem
    if (dest/src.name).resolve()==src.resolve():raise ValueError('Choose a separate output directory')
    if not re.fullmatch(r'[A-Za-z0-9_-]+',name):raise ValueError('Use a URL-safe scene filename')
    folder=dest/name
    if not portable:folder.mkdir(parents=True,exist_ok=True)
    else:dest.mkdir(parents=True,exist_ok=True)
    inline=[]
    if src.suffix=='.json':
        data=with_extras(src,manifest_path)
    else:
        text=src.read_text()
        inspector=inspector and 'id="scanOpen"' in text
        data=json.JSONDecoder().raw_decode(text.split('const assets=',1)[1])[0]
        del text
    index=0
    def store(s):
        nonlocal index
        if not s or len(s)<32768:return s
        prefix,_,body=s.partition(',') if s.startswith('data:') else ('','',s)
        if not re.fullmatch(r'[A-Za-z0-9+/]*={0,2}',body) or len(body)%4:raise ValueError('Bad base64')
        parts=[]
        for start in range(0,len(body),4_000_000):
            v=body[start:start+4_000_000]
            path=folder/f'{index:02}.js'
            if portable:inline.append('<script type="application/octet-stream" id="data-'+path.name+'">'+v+'</script>')
            else:path.write_text('document.currentScript.payload="'+v+'";\n')
            parts.append([path.name,len(v),zlib.adler32(v.encode('ascii'))])
            index+=1
        return dict(prefix=prefix+',' if prefix else '',bytes=len(body)//4*3-(len(body)-len(body.rstrip('='))),parts=parts)
    for k in ('mesh','index','lut','mapSmall','map','field','sunSmall','sun','distance','localMap',
              'compactSmall','compactSun','radiance','direct','indirect','studio'):
        data[k]=store(data[k])
    data['tiles']=[store(v) for v in data['tiles']]
    data['refs']={k:store(v) for k,v in data['refs'].items()}
    data['folder']=None if portable else name+'/'
    manifest=json.dumps(data,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')
    html=player(inspector).replace('__ASSETS__',manifest)
    if portable:html=html.replace('<script>','\n'.join(inline)+'\n<script>',1)
    (dest/(name+'.html')).write_text(html)
    print(name,index,len(manifest))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('destination',type=Path)
    p.add_argument('--portable',action='store_true',help='A single file with deferred, non-executable base64 data')
    p.add_argument('--no-inspector',action='store_true')
    p.add_argument('--manifest',type=Path,help='Include original reference images and lab')
    args=p.parse_args()
    package(args.source,args.destination,args.portable,not args.no_inspector,args.manifest)
