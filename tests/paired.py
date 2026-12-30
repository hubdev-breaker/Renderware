"""Compare static or edited views in two warmed Mesa contexts, alternating the order."""
import os, runpy, sys, time
from pathlib import Path
import numpy as np

def prepare(path, camera):
    old = sys.argv
    sys.argv = ['render.py',path,'unused','skip']
    try:
        env = runpy.run_path(str(Path(__file__).with_name('render.py')))
    finally:
        sys.argv = old
    pose = env['buffers']['views'][camera]['pose']
    def frame():
        surf = env['surf']
        assert env['egl'].eglMakeCurrent(env['d'],surf,surf,env['ctx'])
        clock=time.process_time if os.getenv('CPU_TIME') else time.perf_counter
        start = clock()
        env['view'](camera,*pose)
        elapsed = clock()-start
        assert not env['gl'].glGetError()
        return elapsed*1000
    return frame, pose

if __name__ == '__main__':
    os.environ['BENCH']='1'
    camera=int(os.getenv('CAMERA',0))
    if 'COMPARE_JOB' in os.environ:
        os.environ['PREVIEW']=os.environ['COMPARE_JOB']
        a,pa=prepare(sys.argv[1],camera)
        os.environ['HYBRID']=os.environ.pop('PREVIEW')
        b,pb=prepare(sys.argv[2],camera)
    else:
        (a,pa),(b,pb)=[prepare(p,camera) for p in sys.argv[1:]]
    assert pa==pb
    times=[]
    for i in range(int(os.getenv('PAIRS',30))+6):
        sample = (a(),b()) if i%2==0 else (b(),a())[::-1]
        if i>=6:times.append(sample)
    times=np.array(times)
    print('Median ms',np.median(times,axis=0),'p95 ms',np.percentile(times,95,axis=0),
          'median paired change %',round(100*np.median(times[:,1]/times[:,0]-1),2))
