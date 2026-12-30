"""Render the gallery from the compiled HTML and verify the plane affects the expected region."""
from pathlib import Path
import os,json,subprocess,sys
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]
folder=root/'docs'/'review'
def capture(name,out,views,size,**opts):
    subprocess.run([sys.executable,root/'tests/render.py',root/f'build/{name}.html',out,*map(str,views)],
        env=dict(os.environ,SIZE=size,MSAA='4',PROFILE='medium',COMPACT='0',ADAPTIVE='0',NO_REFLECTION=opts.pop('NO_REFLECTION',''),**opts),check=True)
def check():
    current,probes=[np.array(Image.open(folder/f'{key}.png'),dtype='i') for key in ('runtime','probes')]
    assert current.shape==probes.shape==(1143,1536,3)
    delta=abs(current-probes).max(axis=-1)
    # This test belongs to this gallery and camera, never to the shader or compiler.
    assert not delta[:550].any(), 'Unexpected reflection above the horizon'
    assert np.mean(delta[800:]>4)>.12, 'No substantial reflected detail'
    stats={'width':1536,'height':1143,'changedPixels':int((delta>0).sum()),
           'firstChangedRow':int(np.nonzero(delta)[0].min()),'peakChannelDifference':int(delta.max())}
    for i in range(1,10):
        im=np.array(Image.open(folder/f'detail{i}.png'))
        assert im.shape==(576,864,3) and im.std()>10
    (root/'docs/reflection.json').write_text(json.dumps(stats,indent=2)+'\n')
    print('PASS: detail frames and plane comparison',stats)
if __name__=='__main__':
    if '--check-only' not in sys.argv:
        capture('Aurea',folder/'runtime',[0],'1536x1143')
        (folder/'runtime0.png').replace(folder/'runtime.png')
        capture('Aurea',folder/'probes',[0],'1536x1143',NO_REFLECTION='1')
        (folder/'probes0.png').replace(folder/'probes.png')
        capture('Aurea',folder/'detail',range(1,10),'864x576')
        capture('Casa',root/'docs/casa',[1],'1080x810')
        (root/'docs/casa1.png').replace(root/'docs/casa.png')
    check()
