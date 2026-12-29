"""Check the archived comparison frames. Coordinates belong only to the test."""
from pathlib import Path
from PIL import Image
import json
import numpy as np
folder=Path(__file__).resolve().parents[1]/'docs'/'surfaces'
stats={}
for name in ['corner','pigment','light','leather','sofa','upholstery','curtains','plaster']:
    pair=[np.asarray(Image.open(folder/f'{name}-{version}.png'),dtype='f') for version in ('before','after')]
    assert all(a.shape==(640,960,3) and a.std()>8 for a in pair)
    delta=np.abs(pair[0]-pair[1])
    assert delta.max()>1
    stats[name]={'meanDelta':round(float(delta.mean()),4)}
    if name in ('corner','pigment','light'):
        stats[name]['darkPixels']=[int((a[100:270,570:660].mean(axis=-1)<15).sum()) for a in pair]
assert stats['pigment']['darkPixels']==[0,0]
for key in ('corner','light'):
    before,after=stats[key]['darkPixels']
    assert before>0 and after<before*.5
(folder/'comparison.json').write_text(json.dumps(stats,indent=2)+'\n')
print('PASS: equal frame size, distinct samples, lower dark pixel count in corner')
