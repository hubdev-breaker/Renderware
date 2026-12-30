const el=id=>document.getElementById(id),canvas=el('scene');
function binary(s){let raw=atob(s),a=new Uint8Array(raw.length);for(let i=0;i<a.length;i++)a[i]=raw.charCodeAt(i);return a}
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
async function decode(data){
  const url=await source(data);
  return new Promise((resolve,reject)=>{
    const image=new Image();
    const timer=setTimeout(()=>finish(false),30000);
    function finish(ok){
      clearTimeout(timer);image.onload=image.onerror=null;
      if(ok)resolve(image);else reject(Error('Não foi possível descodificar uma textura.'))
    }
    image.onload=()=>finish(true);image.onerror=()=>finish(false);
    image.src=url
  })
}
if(location.hash==='#menu')el('menu').hidden=false;
async function main(){
  const safe=new URLSearchParams(location.search).get('quality')==='light';
  const gl=canvas.getContext('webgl2',{antialias:!safe,alpha:false});
  if(!gl)throw Error('WebGL 2 indisponível. Abre o HTML num navegador com aceleração gráfica.');
  if(gl.getParameter(gl.MAX_TEXTURE_SIZE)<4096)throw Error('A GPU tem de suportar texturas de 4096 px.');
  if(gl.getParameter(gl.MAX_3D_TEXTURE_SIZE)<Math.max(...assets.grid))
    throw Error('A GPU não suporta o volume de oclusão de '+assets.grid.join('×')+'.');
  const modes=Object.keys(assets.profiles),storageKey='renderware.profile';
  const programs=new Map(),meter=el('meter');
  let component='total',adaptive=false,compact=false,initial='medium',mode=null,uniforms,dirty=true,busy=false,only=false;
  let study=null,lens=[],walk=0,free=false;
  try {
    const saved=localStorage.getItem(storageKey);
    if(modes.includes(saved))initial=saved;
    else if(saved==='max')initial='maximum'
  } catch {}
  if(safe)initial='light';
  // Compile only when a profile is requested. Uniform locations belong to one program.
  let hybrid=false;
  function programFor(name,sparse,adapt){
    const id=name+(hybrid?'-hybrid':'')+(sparse?'-compact':'')+(adapt?'-adaptive':'');
    if(programs.has(id))return programs.get(id);
    const prog=gl.createProgram();
    try {
      const shaders=adapt?(sparse?assets.combinedFS:assets.adaptiveFS):(sparse?assets.compactFS:assets.fs);
      for(const [k,code] of [[gl.VERTEX_SHADER,assets.vs],[gl.FRAGMENT_SHADER,name==='local'?assets.localFS:shaders[name]]]){
        const shader=gl.createShader(k);
        gl.shaderSource(shader,hybrid&&k===gl.FRAGMENT_SHADER?code.replace('\n','\n#define RW_HYBRID\n'):code);gl.compileShader(shader);
        gl.attachShader(prog,shader);gl.deleteShader(shader);
        if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader))
      }
      gl.linkProgram(prog);
      if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
      const locations={};
      for(const key of ['eye','R','U','F','scale','shift','diffuseOnly','light','grain','viewLut','environmentMap','sunVisibility','distances','component','localMap','reflectionPass','viewport','planarMap','scan','sourceCount','deltaCount','restFace','restOffset','liveCount','editCount','rig','captures','finishMap','customField','useCaptures','hasPlane','focusID','captureMode','curve','patchField','bounceField','hasPatch','hasBounce','patchLo','patchSize','volumeInfo','transformed','pivot','center','model','normalMatrix'])
        locations[key]=gl.getUniformLocation(prog,key);
      const item={prog,locations};programs.set(id,item);return item
    }catch(e){gl.deleteProgram(prog);throw e}
  }
  progress('geometria');
  const vertices=gl.createBuffer(),elements=gl.createBuffer(),pages=new Map();
  gl.bindBuffer(gl.ARRAY_BUFFER,vertices);
  await geometry(gl,gl.ARRAY_BUFFER,assets.mesh);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,elements);
  await geometry(gl,gl.ELEMENT_ARRAY_BUFFER,assets.index);
  if(gl.getError()!==gl.NO_ERROR)throw Error('Falhou a transferência da geometria para a GPU.');
  delete assets.index;delete assets.mesh;
  const indexType=assets.indexSize===2?gl.UNSIGNED_SHORT:gl.UNSIGNED_INT;
  for(const draw of assets.draws){
    const base=draw[7];
    if(pages.has(base))continue;
    const vao=gl.createVertexArray();pages.set(base,vao);gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,elements);
    [[3,0],[3,12],[2,24],[2,32],[4,40]].forEach(([size,offset],i)=>{
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i,size,i===4?gl.UNSIGNED_BYTE:gl.FLOAT,false,44,44*base+offset)
    })
  }
  const arr=gl.TEXTURE_2D_ARRAY,tex=gl.TEXTURE_2D;
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);
  gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);
  const activeMaps=new Map();
  function upload(unit,pic,mono=false){
    gl.activeTexture(gl.TEXTURE0+unit);
    const handle=gl.createTexture();
    gl.bindTexture(tex,handle);
    gl.texImage2D(tex,0,mono?gl.R8:gl.RGB8,mono?gl.RED:gl.RGB,gl.UNSIGNED_BYTE,pic);
    gl.texParameteri(tex,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
    gl.texParameteri(tex,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
    gl.texParameteri(tex,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    return handle
  }
  // Decode one map at a time. Restore live bindings while awaiting the next
  // part. Publish the complete set together, or leave the old set untouched.
  async function loadMaps(changes){
    const pending=[];
    try{
      for(const [unit,data] of changes){
        progress(({0:'luz difusa',3:'reflexos',4:'visibilidade solar'})[unit]);
        const pic=await decode(data);
        const handle=upload(unit,pic,unit===4);
        pending.push([unit,handle]);
        pic.removeAttribute('src');
        if(unit===0){
          const key=['map','mapSmall','indirect'].find(k=>assets[k]===data);
          for(const [x,y,w,h,pixels] of assets.patches[key]||[])gl.texSubImage2D(tex,0,x,y,w,h,gl.RGB,gl.UNSIGNED_BYTE,binary(pixels))
        }
        gl.bindTexture(tex,activeMaps.get(unit)||null);
        if(!handle||gl.getError()!==gl.NO_ERROR)throw Error('Memória insuficiente para mudar a qualidade.')
      }
    }catch(e){
      for(const [unit,handle] of pending){
        if(handle)gl.deleteTexture(handle);
        gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(tex,activeMaps.get(unit)||null)
      }
      throw e
    }
    for(const [unit,handle] of pending){
      if(activeMaps.has(unit))gl.deleteTexture(activeMaps.get(unit));
      gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(tex,handle);
      activeMaps.set(unit,handle)
    }
  }
  gl.activeTexture(gl.TEXTURE1);gl.bindTexture(arr,gl.createTexture());
  gl.texStorage3D(arr,1+Math.floor(Math.log2(assets.side)),gl.RGBA8,assets.side,assets.side,assets.tiles.length);
  for(let i=0;i<assets.tiles.length;i++){
    progress('materiais '+(i+1)+'/'+assets.tiles.length);
    const pic=await decode(assets.tiles[i]);
    gl.texSubImage3D(arr,0,0,0,i,assets.side,assets.side,1,gl.RGBA,gl.UNSIGNED_BYTE,pic);
    pic.removeAttribute('src')
  }
  delete assets.tiles;
  gl.generateMipmap(arr);gl.texParameteri(arr,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  gl.enable(gl.DEPTH_TEST);
  progress('cor e superfícies');
  upload(2,await decode(assets.lut));
  if(assets.localMap){upload(6,await decode(assets.localMap));delete assets.localMap}
  // Unpack the R8 distance slices once. The GPU interpolates all three axes.
  const [X,Y,Z]=assets.grid,volume=gl.TEXTURE_3D;
  progress('oclusão 3D');
  const slices=upload(5,await decode(assets.distance),true);
  const fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,tex,slices,0);
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Erro ao preparar a oclusão 3D.');
  gl.bindTexture(volume,gl.createTexture());
  gl.texStorage3D(volume,1,gl.R8,X,Y,Z);
  for(let i=0;i<Z;i++)gl.copyTexSubImage3D(volume,0,0,0,i,(i%assets.pack)*X,Math.floor(i/assets.pack)*Y,X,Y);
  gl.texParameteri(volume,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  for(const axis of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T,gl.TEXTURE_WRAP_R])gl.texParameteri(volume,axis,gl.CLAMP_TO_EDGE);
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.deleteFramebuffer(fb);gl.deleteTexture(slices);
  delete assets.lut;delete assets.distance;
  if(gl.getError()!==gl.NO_ERROR)throw Error('Erro de memória ou formato de textura WebGL.');
  let lastDraw=null,since=0,frames=0;
  const frameTimes=[];
  function showRate(rate){
    const sorted=frameTimes.slice().sort((a,b)=>a-b);
    const p95=sorted.length>=10?' · p95 '+sorted[Math.ceil(.95*sorted.length)-1].toFixed(1)+' ms':'';
    meter.textContent=canvas.width+' × '+canvas.height+' · '+rate+' fps'+p95
  }
  function restartMeter(){
    frameTimes.length=0;lastDraw=null;since=frames=0;showRate("0.0")
  }
  let lastSize="",tanX,tanY,gateScale,gateShift,viewRect;
  function resize(){
    const {pixels,dpr:limit}=assets.profiles[mode];
    const dpr=Math.min(devicePixelRatio,limit,Math.sqrt(pixels/Math.max(1,innerWidth*innerHeight)),
      gl.getParameter(gl.MAX_RENDERBUFFER_SIZE)/Math.max(1,innerWidth,innerHeight));
    const w=Math.max(1,Math.round(innerWidth*dpr)),h=Math.max(1,Math.round(innerHeight*dpr));
    if(canvas.width!==w)canvas.width=w;
    if(canvas.height!==h)canvas.height=h;
    if(canvas.width+"x"+canvas.height!==lastSize){lastSize=w+"x"+h;restartMeter()}
    projection()
  }
  function activateProgram(next){
    gl.useProgram(next.prog);uniforms=next.locations;
    ['light','grain','viewLut','environmentMap','sunVisibility','distances'].forEach((key,i)=>gl.uniform1i(uniforms[key],i));
    gl.uniform1i(uniforms.diffuseOnly,Number(only&&!study))
  }
  async function select(name,sparse=compact,adapt=adaptive,layer=component){
    if(busy||(name===mode&&sparse===compact&&adapt===adaptive&&layer===component))return;
    busy=true;
    let published=false;
    for(const key of [...modes,'compact','adaptive','bake','total','direct','indirect','compare'])el(key).disabled=true;
    try {
      progress('shader '+name);
      const next=programFor(name,sparse,adapt);
      const changeAtlas=!mode||assets.profiles[name].atlas!==assets.profiles[mode].atlas;
      const small=assets.profiles[name].small;
      const changes=[];
      if(layer!==component||(changeAtlas&&layer==='total'))
        changes.push([0,layer==='total'?(small?assets.mapSmall:assets.map):assets[layer]]);
      if(!mode||adapt!==adaptive)changes.push([3,adapt?assets.radiance:assets.field]);
      if(changeAtlas||sparse!==compact)changes.push([4,sparse?(small?assets.compactSmall:assets.compactSun):(small?assets.sunSmall:assets.sun)]);
      if(changes.length)await loadMaps(changes);
      published=true;activateProgram(next);
      if(mode&&mode!==name)lighting.atlasChanged(assets.profiles[name].captureSize);
      mode=name;compact=sparse;adaptive=adapt;component=layer;resize();restartMeter();
      for(const key of ['total','direct','indirect'])el(key).setAttribute('aria-pressed',String(key===component));
      el('adaptive').setAttribute('aria-pressed',String(adaptive));
      el('adaptive').title='Adaptive Radiance · '+assets.radianceMiB[+adaptive]+' MiB de sondas · tecla G';
      el('compact').setAttribute('aria-pressed',String(compact));
      for(const key of modes)el(key).setAttribute('aria-pressed',String(key===name));
      try{localStorage.setItem(storageKey,name)}catch{}
    }catch(e){
      if(!mode)throw e;
      if(published){fatal(e);return}
      notice(e)
    }finally{
      busy=false;
      for(const key of [...modes,'compact','adaptive','bake','total','direct','indirect','compare'])el(key).disabled=false
    }
  }
  await select(initial);
  progress('sondas e visor');
  el('adaptive').onclick=()=>select(mode,compact,!adaptive);
  el('compact').onclick=()=>select(mode,!compact);
  for(const name of modes)el(name).onclick=()=>select(name);
  el('fps').onclick=()=>{
    meter.hidden=!meter.hidden;restartMeter();
    el('fps').setAttribute('aria-pressed',String(!meter.hidden))
  };
  for(const k of ['total','direct','indirect'])el(k).onclick=()=>select(mode,compact,adaptive,k);
  el('bake').onclick=async()=>{
    if(component!=='total'){
      await select(mode,compact,adaptive,'total');
      if(component!=='total')return
    }
    el('passes').hidden=only;
    dirty=true;only=!only;gl.uniform1i(uniforms.diffuseOnly,Number(only));
    el('bake').classList.toggle('active',only);
    el('bake').setAttribute('aria-pressed',String(only));
  };
  function projection(){
    dirty=true;
    const W=canvas.width,H=canvas.height;
    const dim=Math.min(W/3,H/2);
    const w=study?Math.round(dim*3):W,h=study?Math.round(dim*2):H;
    viewRect=[Math.round((W-w)/2),Math.round((H-h)/2),w,h];
    gl.viewport(...viewRect);
    const [f,cx,cy]=lens.length?lens:[916.48,768,512];
    // A 3:2 sensor gate in study mode. Extend the view on other displays.
    const zoom=study?h/1024:Math.min(h/1024,Math.max(w/1536,h*.63/1024));
    const ease=walk*walk*(3-2*walk);
    const wide=Math.min(1.79*h,1.68*w);
    const fpx=(1-ease)*2*f*zoom+ease*wide;
    tanX=(w+Math.abs((1-ease)*2*(cx-768)*zoom))/fpx;
    tanY=(h+Math.abs((1-ease)*2*(512-cy)*zoom))/fpx;
    gateScale=[fpx/w,fpx/h];gl.uniform2f(uniforms.scale,...gateScale);
    gateShift=[(1-ease)*2*(cx-768)*zoom/w,(1-ease)*2*(512-cy)*zoom/h];gl.uniform2f(uniforms.shift,...gateShift);
  }
  addEventListener('resize',resize);
  let p={},t=null,last=performance.now(),drag=null,joy=null,lateral=0,longitudinal=0;
  let keys=new Set();
  function auto(value){
    t=value;
    el('tour').textContent=t===null?'▶ Percurso':'Ⅱ Parar';
    el('tour').classList.toggle('active',t!==null)
  }
  function tour(){
    if(route.length<2)return;
    if(t===null){lens=[];walk=1;free=true;projection()}
    auto(t===null?0:null)
  }
  function place(key){
    const [x,y,z,a,b,...optics]=assets.views[key].pose;
    el("views").value=key;p={x,y,z,a,b};lens=optics;walk=0;free=false;auto(null);projection()
  }
  function reset(){place(0)}
  document.title=assets.title+' · Renderware 3.21';
  assets.views.forEach((v,i)=>el('views').add(new Option(v.label,i)));
  el('views').onchange=e=>{place(+e.target.value);e.target.blur()};
  el('views').hidden=assets.views.length<2;
  el('studio').hidden=!assets.studio;el('tour').hidden=route.length<2;
  reset();
  const scenes=Object.keys(assets.refs);
  const slider=el('slider');
  slider.oninput=()=>el('plate').style.setProperty('--cut',slider.value+'%');
  let comparison=0;
  async function compare(key){
    const ticket=++comparison;
    let reference;
    try{reference=await source(assets.refs[key])}catch(e){if(ticket===comparison)notice(e);return}
    if(ticket!==comparison||busy||visor.paused())return;
    if(component!=='total'){
      await select(mode,compact,adaptive,'total');
      if(component!=='total'||ticket!==comparison)return
    }
    study=key;keys.clear();drag=null;lateral=longitudinal=0;joy=null;
    gl.uniform1i(uniforms.diffuseOnly,0);
    document.body.classList.toggle('studying',true);el('study').hidden=false;
    for(const k of scenes)el('ref'+k).classList.toggle('active',k===key);
    el('reference').src=reference;
    el('reference').alt='Cycles · '+assets.views[key].label;
    place(key)
  }
  for(const k of scenes){
    const btn=document.createElement('button');
    btn.id='ref'+k;btn.textContent=assets.views[k].label;
    btn.onclick=()=>compare(k);el('exit').before(btn)
  }
  el('compare').hidden=!scenes.length;
  el('compare').onclick=()=>{
    const distance=k=>{const [x,y,z]=assets.views[k].pose;return Math.hypot(x-p.x,y-p.y,z-p.z)};
    const current=el('views').value;
    compare(scenes.includes(current)?current:scenes.reduce((a,b)=>distance(a)<distance(b)?a:b))
  };
  el('exit').onclick=()=>{
    comparison++;el('reference').removeAttribute('src');
    study=null;el('study').hidden=true;document.body.classList.toggle('studying',false);
    gl.uniform1i(uniforms.diffuseOnly,Number(only));projection()
  };
  el('studio').onclick=async()=>{
    keys.clear();auto(null);drag=null;joy=null;lateral=longitudinal=0;
    const frame=el('lab');
    try{if(!frame.srcdoc)frame.srcdoc=new TextDecoder().decode(binary(await source(assets.studio)))}catch(e){notice(e);return}
    el('dialog').showModal()
  };
  el('closeLab').onclick=()=>el('dialog').close();
  el('dialog').onclose=()=>{el('lab').removeAttribute('srcdoc');dirty=true};
  el('tools').onclick=()=>{
    const quiet=document.body.classList.toggle('quiet');
    el('tools').setAttribute('aria-pressed',String(!quiet));
    if(quiet){keys.clear();pad.onlostpointercapture()}
  };
  el('tour').onclick=tour;el('reset').onclick=reset;
  el('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
  if(!document.fullscreenEnabled)el('full').hidden=true;
  onkeydown=e=>{
    if(el('dialog').open)return;
    if(!study && el("scanOpen").disabled)return;
    if(!study&&e.code==='KeyB'&&!e.repeat&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&!e.target.matches('input,select')){
      setGI(!lighting.status().enabled);return
    }
    if(!study && visor.hotkey(e))return;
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
    if(e.repeat)return;
    if(!/^(Key[WASDQETR]|Arrow(Left|Right|Up|Down)|ShiftLeft)$/.test(e.code))return;
    keys.add(e.code);
    if(e.code==='KeyT')tour();else if(e.code==='KeyR')reset();else auto(null);
  };
  onkeyup=e=>keys.delete(e.code);
  canvas.onpointerdown=e=>{
    if(drag||visor.dragging())return;
    auto(null);canvas.setPointerCapture(e.pointerId);drag={id:e.pointerId,x:e.clientX,y:e.clientY}
  };
  canvas.onpointermove=e=>{
    if(drag&&drag.id===e.pointerId&&!visor.dragging()){
      dirty=true;free=true;
      const s=3/Math.max(innerWidth,innerHeight);
      p.a+=(e.clientX-drag.x)*s;p.b=clamp(p.b-(e.clientY-drag.y)*s,-1.569,1.569);
      drag.x=e.clientX;drag.y=e.clientY
    }
  };
  canvas.onlostpointercapture=()=>drag=null;
  const pad=el('pad'),stick=el('stick');
  pad.onpointerdown=e=>{
    if(joy!==null)return;
    auto(null);joy=e.pointerId;pad.setPointerCapture(joy);pad.onpointermove(e)
  };
  pad.onpointermove=e=>{
    if(joy!==e.pointerId)return;
    const box=pad.getBoundingClientRect(),x=e.clientX-box.left-box.width/2,y=e.clientY-box.top-box.height/2;
    const radius=box.width/2-22;
    const div=Math.max(radius,Math.hypot(x,y));lateral=x/div;longitudinal=-y/div;
    stick.style.transform='translate('+lateral*radius+'px,'+(-longitudinal*radius)+'px)'
  };
  pad.onlostpointercapture=()=>{joy=null;lateral=longitudinal=0;stick.style.transform=''};
  for(const [id,key] of [['up','KeyE'],['down','KeyQ']]){
    el(id).onpointerdown=e=>{auto(null);el(id).setPointerCapture(e.pointerId);keys.add(key)};
    el(id).onlostpointercapture=()=>keys.delete(key)
  }
  onblur=()=>{keys.clear();drag=null;pad.onlostpointercapture()};
  const has=k=>Number(keys.has(k));
  const plane=assets.render.reflectionPlane;
  let mirror=null;
  function releaseMirror(){
    if(!mirror)return;
    gl.deleteFramebuffer(mirror.fb);gl.deleteTexture(mirror.color);gl.deleteRenderbuffer(mirror.depth);
    mirror=null
  }
  function reflectionTarget(){
    const [, ,width,height]=viewRect;
    const ratio=Math.min(mode==='maximum' ? .75 : .5,1024/Math.max(width,height));
    const w=Math.max(1,Math.floor(width*ratio)),h=Math.max(1,Math.floor(height*ratio));
    if(mirror?.w===w&&mirror.h===h)return mirror;
    releaseMirror();
    const target=gl.createFramebuffer(),color=gl.createTexture(),depth=gl.createRenderbuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER,target);
    gl.activeTexture(gl.TEXTURE7);gl.bindTexture(tex,color);
    gl.texStorage2D(tex,1+Math.floor(Math.log2(Math.max(w,h))),gl.RGBA8,w,h);
    gl.texParameteri(tex,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(tex,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(tex,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,tex,color,0);
    gl.bindRenderbuffer(gl.RENDERBUFFER,depth);
    gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,w,h);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,depth);
    const status=gl.checkFramebufferStatus(gl.FRAMEBUFFER);
    const ok=gl.getError()===gl.NO_ERROR&&status===gl.FRAMEBUFFER_COMPLETE;
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    mirror={w,h,fb:target,color,depth};
    if(!ok){
      releaseMirror();
      throw Error('Sem memória para o reflexo planar. Seleciona Light.')
    }
    return mirror
  }
  const outline=selectionPass(gl,canvas,pages,elements,indexType);
  function frame(now){
    if(halted)return;
    try{render(now)}catch(e){fatal(e)}
  }
  function render(now){
    const dt=clamp((now-last)*.001,0,.06);last=now;
    if(t!==null){
      dirty=true;t+=dt;p=tourAt(t);if(t>=route[route.length-1][0])auto(null)
    }else if(!study&&!visor.dragging()&&(keys.size||lateral||longitudinal||(free&&walk<1))){
      dirty=true;
      p.a+=(has('ArrowRight')-has('ArrowLeft'))*dt*1.77;
      p.b=clamp(p.b+(has('ArrowUp')-has('ArrowDown'))*dt*1.35,-1.569,1.569);
      let x=has('KeyD')-has('KeyA')+lateral,y=has('KeyW')-has('KeyS')+longitudinal;
      if(x||y||['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','KeyQ','KeyE'].some(has))free=true;
      if(free&&walk<1){walk=Math.min(1,walk+dt*2.6);projection()}
      const step=dt*(has('ShiftLeft')?3:1.46)/Math.max(1,Math.hypot(x,y));
      move(p,(x*Math.cos(p.a)+y*Math.sin(p.a))*step,(y*Math.cos(p.a)-x*Math.sin(p.a))*step,dt*(has('KeyE')-has('KeyQ')))
    }
    requestAnimationFrame(frame);
    if(busy)return;
    lighting.flush();
    if(hybrid!==lighting.applied()){
      hybrid=lighting.applied();
      activateProgram(programFor(mode,compact,adaptive));projection();dirty=true
    }
    if(!study)visor.tick(now);
    if(!study&&component==='total'&&!readPoint&&!visor.paused())face=lighting.next();
    if(dirty)syncGI();
    if(!dirty&&!face&&!readPoint){
      if(lastDraw!==null&&now-lastDraw>=900)restartMeter();
      return
    }
    if(!meter.hidden&&dirty){
      if(lastDraw===null)since=now;
      else {
        frames++;frameTimes.push(now-lastDraw);
        if(frameTimes.length>120)frameTimes.shift()
      }
      lastDraw=now;
      if(now-since>=750&&frames){
        showRate((1000*frames/(now-since)).toFixed(1));
        since=now;frames=0
      }
    }
    const wasDirty=dirty;dirty=false;
    const c=Math.cos(p.a),s=Math.sin(p.a),h=Math.cos(p.b),v=Math.sin(p.b);
    function draw(pass,stage=0){
      const flip=pass===1?-1:1,zEye=pass===1?2*plane-p.z:p.z;
      function camera(u){
        lighting.bind(u,stage);visor.bind(u,face,readPoint);
        gl.uniform1i(u.transformed,0);
        gl.uniform1i(u.hasPlane,Number(plane!==undefined&&p.z>plane+.004&&mode!=='light'));
        if(face){
          for(const key of ['eye','R','U','F'])gl.uniform3fv(u[key],face[key]);
          gl.uniform2f(u.scale,1,1);gl.uniform2f(u.shift,0,0);
          gl.uniform1i(u.reflectionPass,0);gl.uniform1i(u.planarMap,2);
          return
        }
        gl.uniform2fv(u.scale,gateScale);gl.uniform2fv(u.shift,gateShift);
        gl.uniform3f(u.eye,p.x,p.y,zEye);gl.uniform3f(u.R,c,-s,0);gl.uniform3f(u.U,-s*v,-c*v,h*flip);gl.uniform3f(u.F,s*h,c*h,v*flip);
        if(plane!==undefined){
          gl.uniform1i(u.reflectionPass,pass);gl.uniform1i(u.planarMap,pass===2?7:2);gl.uniform4f(u.viewport,...viewRect)
        }
      }
      camera(uniforms);
      let switched=false,drawIndex=0,loc=uniforms,previous=false;
      gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      for(const [offset,count,bx,by,bz,radius,gate,base] of assets.draws){
        const edit=stage===3?null:lighting.transforms.get(drawIndex++);
        if(edit?.hidden)continue;
        const x=edit?edit.p[0]:bx,y=edit?edit.p[1]:by,z=edit?edit.p[2]:bz,r=edit?edit.radius:radius;
        if(!lighting.transforms.size&&!face&&pass!==1&&Array.isArray(gate)&&p.y<gate[1]&&(p.x-gate[0])*gate[2]<gate[3]*(gate[1]-p.y))continue;
        const dx=x-p.x,dy=y-p.y,dz=flip*(z-zEye),along=s*dx+c*dy;
        const depth=h*along+v*dz;
        if(!face){
        if(depth+r<.03)continue;
        if(Math.abs(c*dx-s*dy)>Math.max(0,depth)*tanX+r*Math.hypot(1,tanX))continue;
        if(Math.abs(h*dz-v*along)>Math.max(0,depth)*tanY+r*Math.hypot(1,tanY))continue;
        }else{
          const rel=[x-face.eye[0],y-face.eye[1],z-face.eye[2]];
          const dot=b=>rel.reduce((sum,n,i)=>sum+n*b[i],0);
          if(dot(face.F)+r<.03||Math.max(Math.abs(dot(face.R)),Math.abs(dot(face.U)))>dot(face.F)+r*1.415)continue
        }
        // Local draws are contiguous and last. Skip the extra program outside the frustum.
        if(gate==='local'&&!switched){
          const local=programFor('local',false,false),u=local.locations;
          gl.useProgram(local.prog);switched=true;
          loc=u;camera(u);previous=false;
          gl.uniform1i(u.localMap,6);gl.uniform1i(u.grain,1);gl.uniform1i(u.viewLut,2);
          gl.uniform1i(u.diffuseOnly,Number(only&&!study||!!face));
          gl.uniform1i(u.component,component==='direct'?1:component==='indirect'?2:0)
        }
        if(!!edit!==previous)gl.uniform1i(loc.transformed,Number(!!edit));
        previous=!!edit;
        if(edit){
          gl.uniform3f(loc.pivot,bx,by,bz);gl.uniform3fv(loc.center,edit.p);
          gl.uniformMatrix3fv(loc.model,false,edit.matrix);
          gl.uniformMatrix3fv(loc.normalMatrix,false,edit.normal)
        }
        gl.bindVertexArray(pages.get(base));gl.drawElements(gl.TRIANGLES,count,indexType,offset)
      }
      if(switched)gl.useProgram(programFor(mode,compact,adaptive).prog)
    }
    if(face){
      // Never batch work during motion. In idle frames submit up to three
      // faces within a short CPU budget and yield before redrawing the view.
      const deadline=performance.now()+2;
      let budget=wasDirty||mode==='light'?1:mode==='maximum'?2:3;
      do{
        lighting.begin();gl.uniform1i(uniforms.diffuseOnly,1);
        if(face.needsRest){draw(0,3);lighting.storeRest()}
        if(face.stage>1)gl.clearColor(128/255,128/255,128/255,1);
        draw(0,face.stage);
        if(face.stage>1)gl.clearColor(0,0,0,1);
        // A completed face group updates text. The scene only needs another
        // full frame when the entire field becomes visible.
        if(lighting.end(face))syncGI();
        face=--budget>0&&!dirty&&performance.now()<deadline?lighting.next():null
      }while(face);
      gl.uniform1i(uniforms.diffuseOnly,Number(only&&!study));
      gl.viewport(...viewRect);face=null;
      if(!wasDirty&&!dirty)return
    }
    if(readPoint){
      const x=Math.floor(canvas.width*.5),y=Math.floor((canvas.height-1)*.5);
      lighting.begin();gl.viewport(-x,-y,canvas.width,canvas.height);
      gl.disable(gl.DITHER);gl.enable(gl.SCISSOR_TEST);gl.scissor(0,0,1,1);draw(0);
      const id=new Uint8Array(4);gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,id);
      gl.disable(gl.SCISSOR_TEST);gl.enable(gl.DITHER);gl.bindFramebuffer(gl.FRAMEBUFFER,null);
      gl.viewport(...viewRect);readPoint=null;
      visor.read(id);
      if(!wasDirty&&!dirty){visor.draw();return}
    }
    visor.draw();
    const reflect=visor.beauty()&&plane!==undefined&&p.z>plane+.004&&mode!=='light'&&(!only||study);
    if(mode==='light')releaseMirror();
    if(reflect){
      let target;
      try{target=reflectionTarget()}catch(error){
        notice(error);
        draw(0);return
      }
      gl.activeTexture(gl.TEXTURE7);gl.bindTexture(tex,null);
      gl.bindFramebuffer(gl.FRAMEBUFFER,target.fb);
      gl.viewport(0,0,target.w,target.h);draw(1);
      gl.bindFramebuffer(gl.FRAMEBUFFER,null);
      gl.bindTexture(tex,target.color);gl.generateMipmap(tex);
      gl.viewport(...viewRect)
    }
    draw(reflect?2:0);
    const id=visor.outlined();
    if(id>=0)outline(id,lighting.transforms.get(id),{eye:[p.x,p.y,p.z],R:[c,-s,0],U:[-s*v,-c*v,h],F:[s*h,c*h,v],scale:gateScale,shift:gateShift},programFor(mode,compact,adaptive).prog)
  }
  let readPoint=null,face=null;
  // The URL transfers the explicit choice between the menu and the player,
  // including on file://. Fresh entries always default to fixed indirect light.
  const lighting=createLighting(gl,assets,()=>{dirty=true},new URLSearchParams(location.search).get('gi')==='hybrid',assets.profiles[mode].captureSize);
  let lastState='';
  function syncGI(){
    const info=lighting.status();
    const {state,enabled,remaining}=info;
    const key=[state,enabled,remaining,info.modified,component].join('/');
    if(lastState===key)return;
    lastState=key;
    for(const [id,on] of [['giPre',!enabled],['giNew',enabled],['worldPre',!enabled],['worldNew',enabled]]){
      const button=el(id);
      button.setAttribute('aria-pressed',String(on));button.disabled=state==='preview'
    }
    const label={off:'GI fixa',baked:'Híbrida pronta · bake',preview:enabled?'Prévia direta':'GI fixa · a editar',
      pending:'A calcular GI…',active:'GI híbrida ativa',partial:'GI indisponível · prévia'}[state];
    const count=remaining&&state!=='pending'&&state!=='preview'?
      (component==='total'?' · '+remaining+(remaining===1?' sonda':' sondas'):' · sondas em pausa'):'';
    for(const id of ['worldState','scanState']){
      const output=el(id);output.textContent=label+count;output.setAttribute('data-gi',state)
    }
    visor.report()
  }
  function setGI(on){
    if(busy||study||visor.paused())return;
    lighting.select(on);syncGI()
  }
  for(const id of ['worldPre','giPre'])el(id).onclick=()=>setGI(false);
  for(const id of ['worldNew','giNew'])el(id).onclick=()=>setGI(true);
  el('menu').onclick=()=>location.assign('../index.html'+(lighting.status().enabled?'?gi=hybrid':''));
  const visor=createVisor({lighting,
    gl,canvas,place,
    invalidate(){dirty=true},
    camera(){return {p,scale:gateScale,shift:gateShift}},
    async layer(key){
      if(busy)return false;
      await select(mode,compact,adaptive,key);
      return component===key
    },
    ready(){return !busy&&!study},
    stop(){auto(null);keys.clear();drag=null;lateral=longitudinal=0;only=false;
      gl.uniform1i(uniforms.diffuseOnly,0);el('passes').hidden=true;el('bake').classList.remove('active');
      el('bake').setAttribute('aria-pressed','false')},
    aim(point){
      const dx=point[0]-p.x,dy=point[1]-p.y;
      p.a=Math.atan2(dx,dy);p.b=Math.atan2(point[2]-p.z,Math.hypot(dx,dy));
      lens=[];walk=1;free=true;projection()
    },
    measure(){readPoint=true},
    profile(){return mode}
  });
  visor.example(location.search);
  if(halted)return;
  starting=false;phase='renderização';el('status').hidden=true;
  frame(last);
  if(halted)return;
  if(gl.getError()!==gl.NO_ERROR)throw Error('Falhou a primeira imagem WebGL. Experimenta Light.');
  const hint=el('hint');
  hint.textContent=getComputedStyle(pad).display==='none'?'WASD andar · arrastar para olhar · Q / E altura · T percurso':'Usa o círculo para andar e arrasta a imagem para olhar';
  hint.hidden=false;setTimeout(()=>hint.style.opacity=0,5600)
}
main().catch(fatal);
