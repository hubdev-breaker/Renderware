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
  gl.bindTexture(tex,gl.createTexture());
  gl.texImage2D(tex,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,await decode(assets.map));
  gl.texParameteri(tex,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  gl.uniform1i(loc('light'),0);
  gl.activeTexture(gl.TEXTURE1);gl.bindTexture(arr,gl.createTexture());
  gl.texStorage3D(arr,11,gl.RGBA8,1024,1024,7);
  for(let i=0;i<7;i++){
    const pic=await decode(assets.tiles[i]);
    gl.texSubImage3D(arr,0,0,0,i,1024,1024,1,gl.RGBA,gl.UNSIGNED_BYTE,pic)
  }
  delete assets.map;delete assets.tiles;
  gl.generateMipmap(arr);gl.texParameteri(arr,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  gl.uniform1i(loc('grain'),1);gl.enable(gl.DEPTH_TEST);
  gl.activeTexture(gl.TEXTURE2);gl.bindTexture(tex,gl.createTexture());
  gl.texImage2D(tex,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,await decode(assets.lut));
  gl.texParameteri(tex,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  gl.texParameteri(tex,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
  gl.uniform1i(loc('viewLut'),2);
  for(const [i,key,name] of [[3,'field','environmentMap'],[4,'shadow','shadowDepth'],[5,'distance','distances']]){
    gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(tex,gl.createTexture());
    gl.texImage2D(tex,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,await decode(assets[key]));
    gl.texParameteri(tex,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
    gl.texParameteri(tex,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
    gl.texParameteri(tex,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    gl.uniform1i(loc(name),i);delete assets[key]
  }
  if(gl.getError()!==gl.NO_ERROR)throw Error('Erro de memória ou formato de textura WebGL.');
  const eye=loc('eye'),right=loc('R'),up=loc('U'),forward=loc('F'),scale=loc('scale');
  let only=false;
  el('bake').onclick=()=>{
    only=!only;gl.uniform1i(loc('diffuseOnly'),Number(only));
    el('bake').classList.toggle('active',only);
    el('bake').setAttribute('aria-pressed',String(only));
  };
  const shift=loc('shift');
  let study=null,lens=assets.poses.hall.slice(5),walk=0,free=false;
  function resize(){
    let dpr=Math.min(devicePixelRatio,2,Math.sqrt(2900000/(innerWidth*innerHeight)));
    canvas.width=Math.max(1,Math.round(innerWidth*dpr));canvas.height=Math.max(1,Math.round(innerHeight*dpr));
    projection()
  }
  function projection(){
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
    if(study){if(e.code==="Escape")el("exit").onclick();return}
    if(e.repeat)return;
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
      free=true;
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
      t+=dt;p=tourAt(t);if(t>=40)auto(null)
    }else if(!study){
      p.a+=(has('ArrowRight')-has('ArrowLeft'))*dt*1.77;
      p.b=clamp(p.b+(has('ArrowUp')-has('ArrowDown'))*dt*1.35,-1.569,1.569);
      let x=has('KeyD')-has('KeyA')+lateral,y=has('KeyW')-has('KeyS')+longitudinal;
      if(x||y||['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','KeyQ','KeyE'].some(has))free=true;
      if(free&&walk<1){walk=Math.min(1,walk+dt*2.6);projection()}
      const step=dt*(has('ShiftLeft')?3:1.46)/Math.max(1,Math.hypot(x,y));
      move(p,(x*Math.cos(p.a)+y*Math.sin(p.a))*step,(y*Math.cos(p.a)-x*Math.sin(p.a))*step,dt*(has('KeyE')-has('KeyQ')))
    }
    const c=Math.cos(p.a),s=Math.sin(p.a),h=Math.cos(p.b),v=Math.sin(p.b);
    gl.uniform3f(eye,p.x,p.y,p.z);gl.uniform3f(right,c,-s,0);gl.uniform3f(up,-s*v,-c*v,h);gl.uniform3f(forward,s*h,c*h,v);
    gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.drawElements(gl.TRIANGLES,idx.length/4,gl.UNSIGNED_INT,0);
    requestAnimationFrame(frame)
  }
  frame(last);
  el('status').hidden=true;
  const hint=el('hint');
  hint.textContent=getComputedStyle(pad).display==='none'?'WASD andar · arrastar para olhar · Q / E altura · T percurso':'Usa o círculo para andar e arrasta a imagem para olhar';
  hint.hidden=false;setTimeout(()=>hint.style.opacity=0,5600)
}
main().catch(e=>{el('status').textContent=e.message;console.error(e)});

