import {createEngine} from '../runtime/engine.mjs';
import {clamp} from '../contracts/math.mjs';
import {createResources} from './resources.mjs';
import {createMeter} from './meter.mjs';
import {createStatus} from './status.mjs';
import {setupNavigation} from './navigation.mjs';
import {setupComparison} from './comparison.mjs';
import {openExample} from './links.mjs';

export function start(assets,createInspector){
  const el=id=>document.getElementById(id),canvas=el('scene');
  let halted=false,starting=true,phase='WebGL 2';
  function progress(label){
    phase=label;
    if(starting&&!halted)el('status').textContent='A preparar · '+phase
  }
  function fatal(e){
    if(halted)return;
    halted=true;
    el('status').hidden=false;
    el('status').textContent=phase+' · '+e.message;
    el('recovery').hidden=false;
    console.error(e)
  }
  function notice(e){
    if(halted)return;
    el('status').textContent=e.message;el('status').hidden=false;
    setTimeout(()=>{if(!halted)el('status').hidden=true},5000)
  }
  el('retry').onclick=()=>location.reload();
  el('lightBoot').onclick=()=>{
    const url=new URL(location.href);url.searchParams.set('quality','light');location.replace(url.href)
  };
  canvas.addEventListener('webglcontextlost',e=>{
    e.preventDefault();fatal(Error('Perdeu-se o contexto WebGL. Reabre a cena para reconstruir os recursos.'))
  });
  if(location.hash==='#menu')el('menu').hidden=false;
  async function main(){
    const safe=new URLSearchParams(location.search).get('quality')==='light';
    const gl=canvas.getContext('webgl2',{antialias:!safe,alpha:false});
    const modes=Object.keys(assets.profiles),storageKey='renderware.profile';
    const resources=createResources(assets.folder);
    const meter=createMeter(el,canvas),display=createStatus(el);
    let initial='medium',busy=false,only=false,study=false,dirty=true,measure=false,inspector;
    const invalidate=()=>{dirty=true};
    try {
      const saved=localStorage.getItem(storageKey);
      if(modes.includes(saved))initial=saved;
      else if(saved==='max')initial='maximum'
    } catch {}
    if(safe)initial='light';
    const gi=new URLSearchParams(location.search).get('gi');
    const hybrid=gi==='hybrid'||(gi!=='pre'&&!!assets.variant);
    const engine=await createEngine(gl,assets,resources,{initial,hybrid,progress,notice});
    const {controls,quality}=engine;
    const {scene,status,setHybrid,recapture}=controls;
    resources.releaseStartup(assets);
    const nav=setupNavigation({el,canvas,views:assets.views,navigation:assets.navigation,
      invalidate,studying:()=>study,dragging:()=>inspector?.dragging()});
    const {pad}=nav;
    const blocked=()=>busy||!!inspector?.paused();
    let lastSize='';
    function resize(){
      const {pixels,dpr:limit}=assets.profiles[quality().mode];
      const dpr=Math.min(devicePixelRatio,limit,Math.sqrt(pixels/Math.max(1,innerWidth*innerHeight)),
        engine.maxSize/Math.max(1,innerWidth,innerHeight));
      const w=Math.max(1,Math.round(innerWidth*dpr)),h=Math.max(1,Math.round(innerHeight*dpr));
      if(canvas.width!==w)canvas.width=w;
      if(canvas.height!==h)canvas.height=h;
      if(canvas.width+"x"+canvas.height!==lastSize){lastSize=w+"x"+h;meter.reset()}
      nav.projection()
    }
    function reflectQuality(){
      const {mode:name,adaptive,compact,component}=quality();
      resize();meter.reset();
        for(const key of ['total','direct','indirect'])el(key).setAttribute('aria-pressed',String(key===component));
        el('adaptive').setAttribute('aria-pressed',String(adaptive));
        el('adaptive').title='Adaptive Radiance · '+assets.radianceMiB[+adaptive]+' MiB de sondas · tecla G';
        el('compact').setAttribute('aria-pressed',String(compact));
        for(const key of modes)el(key).setAttribute('aria-pressed',String(key===name));
        try{localStorage.setItem(storageKey,name)}catch{}
    }
    function lock(value){
      busy=value;
      for(const key of [...modes,'compact','adaptive','bake','total','direct','indirect','compare'])el(key).disabled=value
    }
    async function select(name,sparse=quality().compact,adapt=quality().adaptive,layer=quality().component){
      const {mode,compact,adaptive,component}=quality();
      if(busy||(name===mode&&sparse===compact&&adapt===adaptive&&layer===component))return;
      lock(true);
      try{
        await engine.select(name,sparse,adapt,layer);
        reflectQuality()
      }catch(e){if(e.fatal)fatal(e);else notice(e)}
      finally{lock(false)}
    }
    async function layer(key){
      if(busy)return false;
      const {mode,compact,adaptive,component}=quality();
      if(component!==key)await select(mode,compact,adaptive,key);
      return quality().component===key
    }
    reflectQuality();lock(false);
    el('adaptive').onclick=()=>select(quality().mode,quality().compact,!quality().adaptive);
    el('compact').onclick=()=>select(quality().mode,!quality().compact);
    for(const name of modes)el(name).onclick=()=>select(name);
    for(const k of ['total','direct','indirect'])el(k).onclick=()=>layer(k);
    el('bake').onclick=async()=>{
      if(!await layer('total'))return;
      el('passes').hidden=only;dirty=true;only=!only;
      el('bake').classList.toggle('active',only);
      el('bake').setAttribute('aria-pressed',String(only));
    };
    addEventListener('resize',resize);
    document.title=assets.title+' · Renderware 3.24';
    setupComparison({el,views:assets.views,refs:assets.refs,studio:assets.studio,source:resources.source,notice,nav,blocked,layer,study:v=>{study=v},invalidate});
    el('tools').onclick=()=>{
      const quiet=document.body.classList.toggle('quiet');
      el('tools').setAttribute('aria-pressed',String(!quiet));
      if(quiet){nav.clear()}
    };
    el('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
    if(!document.fullscreenEnabled)el('full').hidden=true;
    globalThis.onkeydown=e=>{
      if(el('dialog').open)return;
      const {mode}=quality();
      if(!study&&e.code==='KeyB'&&!e.repeat&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&!e.target.matches('input,select')){
        setGI(!status().enabled);return
      }
      if(!study && inspector?.hotkey(e))return;
      if(e.ctrlKey||e.altKey||e.metaKey)return;
      if(e.code==='KeyH'&&!e.repeat&&!study)return el('tools').onclick();
      if(e.target===el('views')&&e.code.startsWith('Arrow'))return;
      if(!e.repeat){
        const key=modes[['Digit1','Digit2','Digit3'].indexOf(e.code)];
        if(key)return select(key);
        if(e.code==='KeyL')return select(modes[(modes.indexOf(mode)+1)%modes.length]);
        if(e.code==='KeyG')return el('adaptive').onclick();
        if(e.code==='KeyP')return el('fps').onclick()
      }
      if(study){if(e.code==="Escape")el("exit").onclick();return}
      nav.keydown(e)
    };
    function syncGI(){display(status(),quality().component,inspector)}
    function setGI(on){
      if(study||blocked())return;
      setHybrid(on);syncGI()
    }
    el('worldPre').onclick=()=>setGI(false);
    el('worldNew').onclick=()=>setGI(true);
    el('menu').onclick=()=>location.assign('../index.html'+(status().enabled?'?gi=hybrid':''));
    inspector=createInspector?.({
      scene,status,setGI,recapture,el,viewIndex:()=>el('views').value,cameraBusy:nav.looking,
      invalidate,layer,place:nav.place,camera:nav.camera,aim:nav.aim,
      ready:()=>!busy&&!study,profile:()=>quality().mode,measure:()=>{measure=true},
      stop(){
        nav.stop();only=false;el('passes').hidden=true;el('bake').classList.remove('active');
        el('bake').setAttribute('aria-pressed','false')
      }
    });
    openExample(location.search,scene,nav.place,notice);
    let last=performance.now();
    function frame(now){
      if(halted)return;
      try{render(now)}catch(e){fatal(e)}
    }
    function render(now){
      const dt=clamp((now-last)*.001,0,.06);last=now;
      nav.step(dt);
      requestAnimationFrame(frame);
      if(busy)return;
      if(!study)inspector?.tick(now);
      if(!dirty&&!measure&&!engine.needsFrame()){meter.count(now,false);return}
      const result=engine.frame({pose:nav.pose(),projection:nav.gate(),cssWidth:innerWidth,
        only,study,...inspector?.view()},{dirty,measure,paused:!!inspector?.paused()});
      dirty=false;measure=false;
      if(result?.sample)inspector?.read(result.sample);
      if(result)inspector?.draw();
      syncGI();meter.count(now,!!result?.drawn)
    }
    if(halted)return;
    starting=false;phase='renderização';el('status').hidden=true;
    frame(last);
    if(halted)return;
    engine.verify();
    const hint=el('hint');
    hint.textContent=getComputedStyle(pad).display==='none'?'WASD andar · arrastar para olhar · Q / E altura · T percurso':'Usa o círculo para andar e arrasta a imagem para olhar';
    hint.hidden=false;setTimeout(()=>hint.style.opacity=0,5600)
  }
  return main().catch(fatal)
}
