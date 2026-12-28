"""Compile and draw each shader combination from a standalone HTML in Mesa GLES."""
import os, subprocess, sys,json,tempfile,hashlib
from pathlib import Path
from PIL import Image
import numpy as np
with tempfile.TemporaryDirectory() as tmp:
    data={}
    for profile in ['light','medium','maximum']:
        for a in range(2):
            for c in range(2):
                key=f'{profile}-{a}-{c}'
                prefix=Path(tmp)/key
                subprocess.run([sys.executable,Path(__file__).with_name('render.py'),sys.argv[1],prefix,'0'],
                    env=dict(os.environ,LP_NUM_THREADS='3',PROFILE=profile,ADAPTIVE=str(a),COMPACT=str(c),SIZE='540x360'),check=True)
                img=np.asarray(Image.open(str(prefix)+'0.png')).astype('f')
                if not (a or c):base=img
                data[key]=dict(mae=float(abs(img-base).mean()),peak=int(abs(img-base).max()))
    Path(sys.argv[2]).write_text(json.dumps(data,indent=2))
