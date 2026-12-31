"""Measure offline builds with fresh Chromium processes and content checks.
Requires Playwright and psutil. CHROME selects a local Chromium binary.
"""
import os,sys,json,time,threading
from pathlib import Path
from playwright.sync_api import sync_playwright
import psutil

# Capture the actual default framebuffer before the compositor discards it.
# No preserveDrawingBuffer flag or CSS comparisons. Trigger only on drawn frames.
HOOK=r"""
(()=>{
const probe=window.diagnostics={frames:[],armed:true,draws:0};
const proto=WebGL2RenderingContext.prototype,draw=proto.drawElements;
const bind=proto.bindFramebuffer,targets=new WeakMap();
proto.bindFramebuffer=function(target,fb){
  if(target!==this.READ_FRAMEBUFFER)targets.set(this,fb);
  return bind.call(this,target,fb)
};
proto.drawElements=function(...args){
  if(!targets.get(this))probe.draws++;
  probe.gl=this;return draw.apply(this,args)};
let prev=0;
function capture(){
  if(!probe.armed||!probe.gl||probe.draws===prev)return;
  const gl=probe.gl,w=gl.drawingBufferWidth,h=gl.drawingBufferHeight;
  if(!w||!h||gl.getParameter(gl.FRAMEBUFFER_BINDING))return;
  const pixels=new Uint8Array(w*h*4);
  gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
  const frame={size:[w,h],samples:gl.getParameter(gl.SAMPLES),draws:probe.draws-prev,
    profile:localStorage.getItem('renderware.profile'),time:performance.now(),
    view:document.getElementById('views').value,
    selected:document.querySelector('#light[aria-pressed=true],#medium[aria-pressed=true],#maximum[aria-pressed=true]')?.id,
    gi:document.getElementById('worldState')?.getAttribute('data-gi')};
  prev=probe.draws;probe.armed=false;
  if(gl.isContextLost())throw Error('context lost');
  const error=gl.getError();
  if(error!==gl.NO_ERROR)throw Error('WebGL error '+error);
  if(pixels.every((x,i)=>i%4===3||x===0))throw Error('blank frame');
  crypto.subtle.digest('SHA-256',pixels).then(result=>{
    frame.hash=Array.from(new Uint8Array(result),n=>n.toString(16).padStart(2,'0')).join('');
    probe.frames.push(frame)
  })
}
const raf=window.requestAnimationFrame;
window.requestAnimationFrame=fn=>raf.call(window,t=>{fn(t);capture()});
new MutationObserver(()=>{if(document.getElementById('status')?.hidden)capture()})
.observe(document,{subtree:true,attributes:true,attributeFilter:['hidden']});
})();
"""

def run(pw,path,args):
    options=dict(args=['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--enable-precise-memory-info'])
    if os.getenv('CHROME'):options['executable_path']=os.environ['CHROME']
    b=pw.chromium.launch(**options)
    try:
        page=b.new_page(viewport={'width':int(os.getenv('WIDTH',640)),'height':int(os.getenv('HEIGHT',416))},device_scale_factor=1)
        page.set_default_timeout(240000)
        page.add_init_script(HOOK)
        errors=[]
        page.on("pageerror",lambda e:(errors.append(str(e)[:240]),print(errors[-1],flush=True)))
        page.on('crash',lambda _:errors.append('crash'))
        cd=page.context.new_cdp_session(page)
        stop=threading.Event()
        samples=[]
        def monitor():
            root=psutil.Process()
            procs={}
            while not stop.is_set():
                rows={'renderer':0,'gpu-process':0}
                for p in root.children(recursive=True):
                    try:
                        if p.pid not in procs:
                            procs[p.pid]=next((s[7:] for s in p.cmdline() if s.startswith('--type=')),None)
                        key=procs[p.pid]
                        if key in rows:rows[key]+=p.memory_info().rss
                    except psutil.Error:pass
                samples.append([rows['renderer'],rows['gpu-process']])
                stop.wait(.025)
        thread=threading.Thread(target=monitor,daemon=True)
        thread.start()
        def wait(i):
            page.wait_for_function('i=>diagnostics.frames.length>i||document.querySelector("#recovery")?.hidden===false',arg=i)
            assert not errors,errors
            assert page.locator('#recovery').is_hidden(),page.locator('#status').text_content()
        def usage():
            values=cd.send('Runtime.getHeapUsage')
            return dict(js=values['usedSize'],backing=values.get('backingStorageSize'),rss=samples[-1])
        try:
            page.goto(path.resolve().as_uri()+os.getenv('QUERY',''),wait_until='domcontentloaded')
            wait(0)
            print('ready',path.name,page.evaluate('diagnostics.frames[0]'),flush=True)
            time.sleep(.1)
            startup=usage()
            peak=[max(e[i] for e in samples) for i in (0,1)]
            peakSum=max(sum(e) for e in samples)
            inline=page.evaluate("""()=>Array.from(document.querySelectorAll('script[id^="data-"]')).reduce((a,n)=>a+n.firstChild.length,0)""")
            cd.send('HeapProfiler.collectGarbage')
            time.sleep(.15)
            settled=usage()
            for i,key in enumerate(args,1):
                page.evaluate("""key=>{
                    diagnostics.armed=true;
                    if(key.startsWith('view')){
                      const e=document.getElementById('views');
                      e.value=key.slice(4);e.dispatchEvent(new Event('change'));
                    }else document.getElementById(key).click()
                }""",key)
                wait(i)
                print(key,i,flush=True)
            frames=page.evaluate('diagnostics.frames')
            assert len(frames)==len(args)+1 and len(samples)>2
            expected=frames[0]['profile']
            for key,frame in zip(['initial']+args,frames):
                if key in ('medium','maximum','light'):expected=key
                assert frame['profile']==frame['selected']==expected,frame
                if key.startswith('view'):assert frame['view']==key[4:],frame
            sessionPeak=max(sum(e) for e in samples)
            assert not errors,errors
            return dict(scene=path.stem,browser=b.version,first=frames[0]['time'],peak=peak,peakSum=peakSum,sessionPeakSum=sessionPeak,
                        startup=startup,settled=settled,inline=inline,frames=frames,steps=['initial']+args,
                        render=page.evaluate('diagnostics.gl.getParameter(diagnostics.gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL)'))
        finally:
            stop.set();thread.join()
    finally:b.close()

if __name__=='__main__':
    with sync_playwright() as pw:
        result=run(pw,Path(sys.argv[1]),sys.argv[3:])
        Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n')
        print(result['scene'],round(result['first']),[round(n/2**20) for n in result['peak']],result['settled'],len(result['frames']),result['render'])
