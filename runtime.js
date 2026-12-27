const el=id=>document.getElementById(id),canvas=el('scene');
function binary(s){let raw=atob(s),a=new Uint8Array(raw.length);for(let i=0;i<a.length;i++)a[i]=raw.charCodeAt(i);return a}
function decode(s){
  return new Promise((resolve,reject)=>{
    const image=new Image();
    image.onload=()=>resolve(image);
    image.onerror=()=>reject(Error('Falha ao ler uma textura.'));
    image.src=s;
  })
}
async function main(){
  const gl=canvas.getContext('webgl2',{antialias:true,alpha:false});
  if(!gl||gl.getParameter(gl.MAX_TEXTURE_SIZE)<4096)throw Error('Abre o HTML num navegador com WebGL 2 e texturas de 4096 px.');
  const prog=gl.createProgram();
  for(const [k,code] of [[gl.VERTEX_SHADER,assets.vs],[gl.FRAGMENT_SHADER,assets.fs]]){
    const shader=gl.createShader(k);
    gl.shaderSource(shader,code);gl.compileShader(shader);
    if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));
    gl.attachShader(prog,shader)
  }
  gl.linkProgram(prog);
  if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
  gl.useProgram(prog);
  const loc=k=>gl.getUniformLocation(prog,k);
  const idx=binary(assets.index);
  for(const [target,data] of [[gl.ARRAY_BUFFER,binary(assets.mesh)],[gl.ELEMENT_ARRAY_BUFFER,idx]]){
    gl.bindBuffer(target,gl.createBuffer());gl.bufferData(target,data,gl.STATIC_DRAW)
  }
  delete assets.index;delete assets.mesh;
  [[3,0],[3,12],[2,24],[2,32],[4,40]].forEach(([size,offset],i)=>{
    gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,size,gl.FLOAT,false,56,offset)
  });
  const arr=gl.TEXTURE_2D_ARRAY,tex=gl.TEXTURE_2D;
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);
  gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);
  const quality=el('quality'),storageKey='renderware.casa.profile';
  let light=matchMedia('(pointer: coarse)').matches,activeMaps=[],dirty=true;
  try {
    const saved=localStorage.getItem(storageKey);
    if(saved==='light'||saved==='max')light=saved==='light'
  } catch {}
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
  // Upload just the selected atlases. Keep the previous pair until both
  // replacement textures are complete so a failed switch can be rolled back.
  async function loadMaps(small){
    const [map,sun]=await Promise.all([decode(small?assets.mapSmall:assets.map),decode(small?assets.sunSmall:assets.sun)]);
    const next=[upload(0,map),upload(4,sun,true)];
    if(gl.getError()!==gl.NO_ERROR){
      next.forEach(t=>gl.deleteTexture(t));
      activeMaps.forEach((t,i)=>{gl.activeTexture(gl.TEXTURE0+(i?4:0));gl.bindTexture(tex,t)});
      throw Error('Memória insuficiente para mudar a qualidade.')
    }
    activeMaps.forEach(t=>gl.deleteTexture(t));activeMaps=next;
    light=small;
    quality.setAttribute('aria-checked',String(light));
    quality.title=light?'Light · ativar Máx. 4K':'Máx. 4K · ativar Light'
  }
  gl.uniform1i(loc('light'),0);gl.uniform1i(loc('sunVisibility'),4);
  gl.activeTexture(gl.TEXTURE1);gl.bindTexture(arr,gl.createTexture());
  gl.texStorage3D(arr,11,gl.RGBA8,1024,1024,7);
  for(let i=0;i<7;i++){
    const pic=await decode(assets.tiles[i]);
    gl.texSubImage3D(arr,0,0,0,i,1024,1024,1,gl.RGBA,gl.UNSIGNED_BYTE,pic)
  }
  delete assets.tiles;
  gl.generateMipmap(arr);gl.texParameteri(arr,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  gl.uniform1i(loc('grain'),1);gl.enable(gl.DEPTH_TEST);
  upload(2,await decode(assets.lut));gl.uniform1i(loc('viewLut'),2);
  upload(3,await decode(assets.field));gl.uniform1i(loc('environmentMap'),3);
  // Unpack the R8 distance slices once. The GPU interpolates all three axes.
  const [X,Y,Z]=assets.grid,volume=gl.TEXTURE_3D;
  const slices=upload(5,await decode(assets.distance),true);
  const fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,tex,slices,0);
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Erro ao preparar a oclusão 3D.');
  gl.bindTexture(volume,gl.createTexture());
  gl.texStorage3D(volume,1,gl.R8,X,Y,Z);
  for(let i=0;i<Z;i++)gl.copyTexSubImage3D(volume,0,0,0,i,(i%8)*X,Math.floor(i/8)*Y,X,Y);
  gl.texParameteri(volume,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  for(const axis of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T,gl.TEXTURE_WRAP_R])gl.texParameteri(volume,axis,gl.CLAMP_TO_EDGE);
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.deleteFramebuffer(fb);gl.deleteTexture(slices);
  gl.uniform1i(loc('distances'),5);
  delete assets.lut;delete assets.field;delete assets.distance;
  if(gl.getError()!==gl.NO_ERROR)throw Error('Erro de memória ou formato de textura WebGL.');
  await loadMaps(light);
  quality.disabled=false;
  quality.onclick=async()=>{
    if(quality.disabled)return;
    quality.disabled=true;
    try {
      await loadMaps(!light);
      resize();
      try{localStorage.setItem(storageKey,light?'light':'max')}catch{}
    }catch(e){
      el('status').textContent=e.message;el('status').hidden=false;
      setTimeout(()=>el('status').hidden=true,4000)
    }finally{quality.disabled=false}
  };
  const eye=loc('eye'),right=loc('R'),up=loc('U'),forward=loc('F'),scale=loc('scale');
  let only=false;
  el('bake').onclick=()=>{
    dirty=true;only=!only;gl.uniform1i(loc('diffuseOnly'),Number(only));
    el('bake').classList.toggle('active',only);
    el('bake').setAttribute('aria-pressed',String(only));
  };
  const shift=loc('shift');
  let study=null,lens=assets.poses.hall.slice(5),walk=0,free=false;
  function resize(){
    const budget=light?1048576:3840*2160;
    const dpr=Math.min(devicePixelRatio,light?1.5:3,Math.sqrt(budget/Math.max(1,innerWidth*innerHeight)),
      gl.getParameter(gl.MAX_RENDERBUFFER_SIZE)/Math.max(1,innerWidth,innerHeight));
    canvas.width=Math.max(1,Math.round(innerWidth*dpr));canvas.height=Math.max(1,Math.round(innerHeight*dpr));
    projection()
  }
  function projection(){
    dirty=true;
    const W=canvas.width,H=canvas.height;
    const dim=Math.min(W/3,H/2);
    const w=study?Math.round(dim*3):W,h=study?Math.round(dim*2):H;
    gl.viewport(Math.round((W-w)/2),Math.round((H-h)/2),w,h);
    const [f,cx,cy]=lens.length?lens:[916.48,768,512];
    // A 3:2 sensor gate in study mode. Extend the view on other displays.
    const zoom=study?h/1024:Math.min(h/1024,Math.max(w/1536,h*.63/1024));
    const ease=walk*walk*(3-2*walk);
    const wide=Math.min(1.79*h,1.68*w);
    const fpx=(1-ease)*2*f*zoom+ease*wide;
    gl.uniform2f(scale,fpx/w,fpx/h);
    gl.uniform2f(shift,(1-ease)*2*(cx-768)*zoom/w,(1-ease)*2*(512-cy)*zoom/h);
  }
  resize();addEventListener('resize',resize);
  let p=start(),t=null,last=performance.now(),drag=null,joy=null,lateral=0,longitudinal=0;
  let keys=new Set();
  function auto(value){
    t=value;
    el('tour').textContent=t===null?'▶ Percurso':'Ⅱ Parar';
    el('tour').classList.toggle('active',t!==null)
  }
  function tour(){
    if(t===null){lens=[];walk=1;free=true;projection()}
    auto(t===null?0:null)
  }
  function place(key){
    const [x,y,z,a,b,...optics]=assets.poses[key];
    p={x,y,z,a,b};lens=optics;walk=0;free=false;auto(null);projection()
  }
  function reset(){place('hall')}
  reset();
  const scenes=Object.keys(assets.refs);
  const slider=el('slider');
  slider.oninput=()=>el('plate').style.setProperty('--cut',slider.value+'%');
  function compare(key){
    study=key;keys.clear();drag=null;lateral=longitudinal=0;joy=null;
    gl.uniform1i(loc('diffuseOnly'),0);
    document.body.classList.toggle('studying',true);el('study').hidden=false;
    for(const k of scenes)el(k).classList.toggle('active',k===key);
    el('reference').src=assets.refs[key];
    el('reference').alt='Cycles · '+el(key).textContent;
    place(key)
  }
  for(const k of ['hall','room','chair','handle','threshold','window']){
    el(k).hidden=!assets.refs[k];el(k).onclick=()=>compare(k)
  }
  el('compare').hidden=!scenes.length;
  el('compare').onclick=()=>compare((p.y>7.55&&assets.refs.room)?'room':scenes[0]);
  el('exit').onclick=()=>{
    study=null;el('study').hidden=true;document.body.classList.toggle('studying',false);
    gl.uniform1i(loc('diffuseOnly'),Number(only));projection()
  };
  el('tour').onclick=tour;el('reset').onclick=reset;
  el('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
  if(!document.fullscreenEnabled)el('full').hidden=true;
  onkeydown=e=>{
    if(e.code==='KeyL'&&!e.repeat){quality.click();return}
    if(study){if(e.code==="Escape")el("exit").onclick();return}
    if(e.repeat)return;
    if(!/^(Key[WASDQETR]|Arrow(Left|Right|Up|Down)|ShiftLeft)$/.test(e.code))return;
    keys.add(e.code);
    if(e.code==='KeyT')tour();else if(e.code==='KeyR')reset();else auto(null);
  };
  onkeyup=e=>keys.delete(e.code);
  canvas.onpointerdown=e=>{
    if(drag)return;
    auto(null);canvas.setPointerCapture(e.pointerId);drag={id:e.pointerId,x:e.clientX,y:e.clientY}
  };
  canvas.onpointermove=e=>{
    if(drag&&drag.id===e.pointerId){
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
    const box=pad.getBoundingClientRect(),x=e.clientX-box.left-57,y=e.clientY-box.top-57;
    const div=Math.max(35,Math.hypot(x,y));lateral=x/div;longitudinal=-y/div;
    stick.style.transform='translate('+lateral*35+'px,'+(-longitudinal*35)+'px)'
  };
  pad.onlostpointercapture=()=>{joy=null;lateral=longitudinal=0;stick.style.transform=''};
  for(const [id,key] of [['up','KeyE'],['down','KeyQ']]){
    el(id).onpointerdown=e=>{auto(null);el(id).setPointerCapture(e.pointerId);keys.add(key)};
    el(id).onlostpointercapture=()=>keys.delete(key)
  }
  onblur=()=>{keys.clear();drag=null;pad.onlostpointercapture()};
  const has=k=>Number(keys.has(k));
  function frame(now){
    const dt=clamp((now-last)*.001,0,.06);last=now;
    if(t!==null){
      dirty=true;t+=dt;p=tourAt(t);if(t>=40)auto(null)
    }else if(!study&&(keys.size||lateral||longitudinal||(free&&walk<1))){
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
    if(!dirty)return;
    dirty=false;
    const c=Math.cos(p.a),s=Math.sin(p.a),h=Math.cos(p.b),v=Math.sin(p.b);
    gl.uniform3f(eye,p.x,p.y,p.z);gl.uniform3f(right,c,-s,0);gl.uniform3f(up,-s*v,-c*v,h);gl.uniform3f(forward,s*h,c*h,v);
    gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.drawElements(gl.TRIANGLES,idx.length/4,gl.UNSIGNED_INT,0);
  }
  frame(last);
  el('status').hidden=true;
  const hint=el('hint');
  hint.textContent=getComputedStyle(pad).display==='none'?'WASD andar · arrastar para olhar · Q / E altura · T percurso':'Usa o círculo para andar e arrasta a imagem para olhar';
  hint.hidden=false;setTimeout(()=>hint.style.opacity=0,5600)
}
main().catch(e=>{el('status').textContent=e.message;console.error(e)});

