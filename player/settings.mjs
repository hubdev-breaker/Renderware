// Display and pacing belong to the player. Render passes and allocations stay
// in the engine. No local storage is changed by opening this panel.
const defaults=Object.freeze({scale:100,dpr:0,pixels:0,cap:0,mirror:-1,mirrorLimit:1024,capture:0,faces:0,workMs:2});
const inputs={sScale:'scale',sCap:'cap',sDpr:'dpr',sPixels:'pixels',sMirror:'mirror',
  sMirrorLimit:'mirrorLimit',sCapture:'capture',sFaces:'faces',sWork:'workMs'};

export function pixelRatio(profile,settings,width,height,density,max){
  const limit=settings.dpr||profile.dpr,pixels=settings.pixels||profile.pixels;
  return Math.min(density*settings.scale/100,limit,Math.sqrt(pixels/Math.max(1,width*height)),
    max/Math.max(1,width,height))
}

export function bootSettings(){
  // Page-local handoff for a deliberate MSAA restart. Never store a user's
  // geometry or rig in the query string, localStorage or another tab.
  const state=globalThis.history?.state;
  const restore=state?.rwResume;
  const safe=new URLSearchParams(location.search).get('quality')==='light';
  const antialias=typeof state?.rwMSAA==='boolean'?state.rwMSAA:!safe;
  const values={...defaults};
  if(restore){
    for(const [k,v] of Object.entries(restore.values||{})){
      if(!Object.hasOwn(values,k)||!Number.isFinite(v))continue;
      if(k==='scale'?(v>=50&&v<=200):v>=-1&&v<=16777216)values[k]=v
    }
  }
  return {values,restore,antialias,safe}
}

function mipBytes(side,layers){
  let sum=0;
  for(let s=side;s>=1;s=Math.floor(s/2))sum+=s*s*4*layers;
  return sum
}
const binaryBytes=data=>data.bytes??(data.length/4*3-(data.endsWith('==')?2:data.endsWith('=')?1:0));
const size=bytes=>(bytes/1048576).toFixed(1).replace('.',',')+' MiB';
const pair=arr=>arr?.[0]?arr.join(' × '):'—';
const num=n=>n.toLocaleString('pt-PT');
const profiles={sLight:'light',sMedium:'medium',sMaximum:'maximum'};

export function setupSettings({el,engine,assets,settings,nav,meter,select,setGI,resize,blocked,notice,fatal}){
  const {values,restore,antialias}=settings;
  const {scene,status}=engine.controls;
  const panel=el('settings');
  let scaling=false,next=0,last=0,measuring=false,start=null,intervals=[],request=antialias,limitedUntil=0;
  const put=(id,value)=>{const node=el(id);if(node.textContent!==value)node.textContent=value};
  const pressed=(id,value)=>el(id).setAttribute('aria-pressed',String(value));
  const error=msg=>{el('sError').hidden=!msg;put('sError',msg)};
  function showAA(){
    el('sRestart').hidden=request===antialias;
    put('sAAHint',request===antialias?
      'O navegador escolhe as amostras. Mudar o MSAA requer reabrir a cena.':
      'A câmara e as edições confirmadas serão recuperadas. O histórico de desfazer será reiniciado.')
  }
  function refresh(){
    if(!panel.open)return;
    const q=engine.quality(),g=engine.info(),rig=scene.snapshot(),s=status();
    const profile=assets.profiles[q.mode];
    for(const [id,mode] of Object.entries(profiles))pressed(id,q.mode===mode);
    for(const [id,k] of Object.entries(inputs)){
      if(id==='sScale'&&scaling)continue;
      const value=String(values[k]);
      if(el(id).value!==value)el(id).value=value
    }
    el('sRadiance').value=String(+q.adaptive);el('sCompact').value=String(+q.compact);
    el('sAA').value=String(+request);showAA();
    pressed('sPre',!s.enabled);pressed('sHybrid',s.enabled);
    el('sPre').disabled=el('sHybrid').disabled=s.state==='preview';
    put('sGI',el('worldState').textContent);
    put('sRequest',antialias?'Pedido ativo':'Pedido desligado');
    put('sAAReal',g.samples>0?g.samples+'×':'Não');
    put('sBuffer',g.buffer.join('×'));
    put('sProfile','Por perfil · até '+g.probes+' sondas por amostra · '+g.steps+' passos de visibilidade');
    if(!scaling)put('sPercent',values.scale+'%');
    const density=g.buffer[0]/Math.max(1,innerWidth);
    put('sDensity','DPR '+density.toFixed(2)+' de '+devicePixelRatio.toFixed(2)+
      (density+.005<devicePixelRatio*values.scale/100?' · limitado':''));
    put('sLimitInfo','Escala aplicada ao DPR do ecrã antes dos limites. Atuais · DPR '+(values.dpr||profile.dpr)+
      ' · '+num(values.pixels||profile.pixels)+' píxeis · lado até '+num(g.maxSize)+' px.');
    put('sRadianceInfo',pair(g.environment));put('sSunInfo',pair(g.sun));
    el('sPlane').hidden=!g.planar;
    const off=g.mirror===0||g.mirror<0&&q.mode==='light';
    el('sMirrorLimit').disabled=off;
    put('sMirrorInfo',off?'Desligado':g.reflection?pair(g.reflection):'Fora deste passe');
    put('sCaptureInfo',g.storage.side+' × '+g.storage.side+' px · '+s.captured+' prontas');
    put('sDraws',num(g.draws)+' · '+num(g.triangles));
    put('sMesh',size(binaryBytes(assets.mesh)+binaryBytes(assets.index)));
    put('sTiles',assets.tiles.length+' × '+assets.side+'²');
    put('sMaterial',size(mipBytes(assets.side,assets.tiles.length)));
    const [side,count]=assets.surfaceLayout;
    put('sFinish',count+' × '+side+'² · '+size(mipBytes(side,count)));
    put('sAtlas',pair(g.atlas));put('sVolume',assets.grid.join(' × '));
    put('sRig',rig.lights.length+' · '+rig.probes.length);
    put('sProbeMemory',size(mipBytes(g.storage.side,g.storage.faces)+g.storage.rest*g.storage.side**2*4));
    put('sTextureLimit',num(g.maxTexture)+' px')
  }
  function rate(){
    if(!intervals.length){
      put('sRate','—');put('sTime','Em repouso');return
    }
    const avg=intervals.reduce((a,b)=>a+b,0)/intervals.length;
    const p=intervals.slice().sort((a,b)=>a-b)[Math.ceil(intervals.length*.95)-1];
    put('sRate',(1000/avg).toFixed(1));
    put('sTime',avg.toFixed(1)+' ms'+(intervals.length>=10?' · P95 '+p.toFixed(1):' · '+intervals.length+' intervalos'))
  }
  let result=false,completed=0;
  const {completion}=engine;
  function test(on){
    completion.reset();result=false;completed=0;
    measuring=on;start=null;last=0;intervals.length=0;
    put('sMeasure',on?'Parar':'Medir 5 s');
    pressed('sMeasure',on);rate();
    if(on){
      // Drain previous work before starting the clock.
      try{completion.mark();put('sTime','A aguardar a GPU…')}
      catch(e){test(false);error(e.message)}
    }
  }
  function ready(){
    try{
      const {done,waiting}=completion.poll();
      const now=performance.now();
      if(start===null){
        if(waiting)return false;
        start=now;put('sTime','A medir…')
      }else completed+=done;
      const elapsed=now-start,ending=elapsed>=5000;
      if(ending&&!waiting&&completed){
        measuring=false;result=true;
        put('sMeasure','Medir 5 s');pressed('sMeasure',false)
      }
      if(completed&&(now>=next||result)){
        put('sRate',(1000*completed/elapsed).toFixed(1));
        put('sTime',(result?'Teste · ':'')+(elapsed/completed).toFixed(1)+' ms · '+completed+' fot.')
      }
      return !ending&&waiting<2
    }catch(e){test(false);error(e.message);return false}
  }
  function tick(now,drawn){
    if(!panel.open)return;
    if(measuring&&drawn){
      try{completion.mark()}catch(e){test(false);error(e.message)}
    }else if(drawn&&!result){
      if(last&&now>last)intervals.push(now-last);
      if(intervals.length>120)intervals.shift();
      last=now
    }
    if(now<next)return;
    next=now+350;
    if(!measuring&&!result){
      if(now-last>1000){last=0;intervals.length=0}
      rate()
    }
    refresh()
  }
  function allow(now){
    if(measuring&&!ready())return false;
    if(!values.cap)return true;
    if(now+.25<limitedUntil)return false;
    const gap=1000/values.cap;
    limitedUntil=(now-limitedUntil>=gap?now:limitedUntil)+gap;
    return true
  }
  function clearTest(){test(false);limitedUntil=0;meter.reset()}
  function apply(changes){
    if(blocked())return;
    error('');
    const candidate={...values,...changes};
    try{
      if(!engine.configure(candidate))return;
      Object.assign(values,candidate);
      clearTest();resize();refresh()
    }catch(e){
      if(e instanceof RangeError){error(e.message);refresh()}
      else fatal(e)
    }
  }
  function open(){
    if(blocked()||panel.open)return;
    nav.clear();request=antialias;error('');next=0;test(false);
    panel.showModal();el('sBody').scrollTop=0;
    refresh()
  }
  function close(){panel.close()}
  panel.onclose=()=>{scaling=false;test(false);nav.clear()};
  panel.onclick=e=>{if(e.target===panel&&e.clientX<panel.getBoundingClientRect().left)close()};
  el('tune').onclick=open;el('tune').disabled=false;
  el('sDone').onclick=el('sClose').onclick=close;
  el('sMeasure').onclick=()=>test(!measuring);
  for(const [id,k] of Object.entries(inputs)){
    el(id).onchange=()=>apply({[k]:Number(el(id).value)})
  }
  // Preview the percentage while dragging. Reallocate targets only on commit.
  el('sScale').oninput=()=>{
    scaling=true;put('sPercent',el('sScale').value+'%')
  };
  el('sScale').onchange=()=>{scaling=false;apply({scale:Number(el('sScale').value)})};
  el('sScale').onpointercancel=()=>{scaling=false;refresh()};
  el('sScale').onblur=()=>{if(scaling){scaling=false;refresh()}};
  el('sOne').onclick=()=>apply({scale:100});
  async function change(...args){error('');clearTest();await select(...args);refresh()}
  for(const [id,mode] of Object.entries(profiles))el(id).onclick=()=>change(mode);
  el('sRadiance').onchange=()=>change(engine.quality().mode,engine.quality().compact,el('sRadiance').value==='1');
  el('sCompact').onchange=()=>change(engine.quality().mode,el('sCompact').value==='1');
  for(const [id,value] of [['sPre',false],['sHybrid',true]]){
    el(id).onclick=()=>{clearTest();setGI(value);refresh()}
  }
  el('sAA').onchange=()=>{request=el('sAA').value==='1';showAA()};
  el('sRestart').onclick=()=>{
    if(request===antialias||blocked())return;
    try{
      const q=engine.quality();
      const data={title:assets.title,mode:q.mode,compact:q.compact,adaptive:q.adaptive,
        values:{...values},hybrid:status().enabled,view:nav.saveView(),rig:scene.exportRig()};
      history.replaceState({...history.state,rwMSAA:request,rwResume:data},'');
      location.reload()
    }catch{error('Não foi possível preservar a sessão. A cena continua aberta.')}
  };
  el('sReset').onclick=async()=>{
    if(blocked())return;
    request=true;
    await change('medium',false,false);
    setGI(false);apply(defaults)
  };
  function lock(on){
    el('sInputs').disabled=el('sMeasure').disabled=el('sReset').disabled=on;
    if(!on)refresh()
  }
  if(restore){
    try{
      scene.importRig(restore.rig);nav.restoreView(restore.view);engine.configure(values);
      const {rwResume,...rest}=history.state;history.replaceState(rest,'');
      open()
    }catch(e){notice(e)}
  }
  return {open,lock,tick,allow,measuring:()=>measuring,report:msg=>{if(panel.open)error(msg)}}
}
