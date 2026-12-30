"""Verify all base64 fields in both derivatives against the standalone compiler output."""
import sys,re,json,zlib,base64,hashlib
from pathlib import Path
def payload(path):
    return json.JSONDecoder().raw_decode(path.read_text().split('const assets=',1)[1])[0]
def verify(src,dest,portable):
    inline=dict(re.findall(r'<script type="application/octet-stream" id="data-([^"]+)">([^<]+)</script>',dest.read_text())) if portable else {}
    package=payload(dest)
    folder=package.pop('folder')
    assert (folder is None)==portable
    used=set()
    def restore(q):
        if isinstance(q,list):return [restore(o) for o in q]
        if not isinstance(q,dict):return q
        if 'parts' not in q:return {k:restore(v) for k,v in q.items()}
        body=[]
        for key,n,check in q['parts']:
            used.add(key)
            if portable:v=inline[key]
            else:
                code=(dest.parent/folder/key).read_text()
                v=re.fullmatch(r'document\.currentScript\.payload="([^"]+)";\n',code)[1]
            assert len(v)==n and zlib.adler32(v.encode('ascii'))==check
            assert key==hashlib.sha256(v.encode('ascii')).hexdigest()+'.js'
            body.append(v)
        v=''.join(body)
        assert len(base64.b64decode(v,validate=True))==q['bytes']
        return q['prefix']+v
    assert restore(package)==payload(src)
    if portable:assert used==set(inline)
    else:assert folder=='parts/'
    print(dest.name, 'inline' if portable else 'split',len(used),'complete parts')
    return used
if __name__=='__main__':
    build,dist,portable=map(Path,sys.argv[1:])
    parts=[]
    for stem in ('Casa.html','Aurea.html'):
        keys=verify(build/stem,dist/stem,False)
        assert verify(build/stem,portable/stem,True)==keys
        parts.append(keys)
    assert parts[0]&parts[1], 'Expected one shared procedural texture array'
    print('Shared parts',len(parts[0]&parts[1]))
