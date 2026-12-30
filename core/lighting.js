// One lighting state per scene. The renderer and editor consume this model.
// No DOM, camera controls or inspection state is required to run it.
function createLighting(gl,assets,invalidate,enabled=false,side=64){
  const initial=assets.lighting,json=JSON.stringify;
  const sub=(a,b)=>a.map((v,i)=>v-b[i]),mul=(a,k)=>a.map(v=>v*k);
  const norm=a=>Math.hypot(...a),unit=a=>mul(a,1/Math.max(1e-12,norm(a)));
  const limit=24;
  const faces=[
    [[1,0,0],[0,-1,0],[0,0,1]],[[-1,0,0],[0,1,0],[0,0,1]],
    [[0,1,0],[1,0,0],[0,0,1]],[[0,-1,0],[-1,0,0],[0,0,1]],
    [[0,0,1],[1,0,0],[0,-1,0]],[[0,0,-1],[1,0,0],[0,1,0]]
  ];
  const math=transformMath(),transforms=new Map();
  const init={
    assets:assets.draws.map(d=>({p:d.slice(2,5),rotation:[0,0,0],scale:[1,1,1]})),
    lights:initial.area.map((q,i)=>({...q,source:i,gain:1})),
    probes:initial.probes.slice(0,initial.customCount??initial.probes.length).map((q,i)=>({...q,source:i,radius:q.radius??Math.max(1,norm(sub(q.hi,q.lo))*.68)}))
  };
  const state=JSON.parse(json(init));
  if(initial.area.length>limit||init.probes.length>limit)throw Error('Máximo de 24 luzes de área e 24 sondas.');
  let revision=0,editing=false,stale=false,active=null,custom=false;
  let edits=0,deltas=[],lastJob='',dirty=false;
  const queue=new Set(),captured=new Map(),ready=new Map();
  function invalidateScene(){revision++;invalidate()}
  function rebuild(i){
    const q=state.assets[i];
    if(json(q)===json(init.assets[i]))transforms.delete(i);
    else transforms.set(i,{...math.object(q,assets.draws[i][5]),hidden:!!q.hidden})
  }
  const setUnit=i=>gl.activeTexture(gl.TEXTURE0+i);
  const array=gl.TEXTURE_2D_ARRAY,tex=gl.TEXTURE_2D;
  function texture(i,target){
    setUnit(i);const h=gl.createTexture();gl.bindTexture(target,h);return h
  }
  texture(8,array);gl.texStorage3D(array,9,gl.RGBA8,256,256,4);
  gl.texSubImage3D(array,0,0,0,0,256,256,4,gl.RGBA,gl.UNSIGNED_BYTE,binary(assets.surfaceData));
  gl.generateMipmap(array);delete assets.surfaceData;
  texture(9,tex);
  const data=new Float32Array(96*20);
  gl.texStorage2D(tex,1,gl.RGBA32F,5,96);
  for(const key of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(tex,key,gl.NEAREST);
  // A complete placeholder keeps samplers valid without reserving 144 faces up front.
  let captures=null;
  function placeholder(){
    captures=texture(10,array);
    gl.texStorage3D(array,1,gl.RGBA8,1,1,1)
  }
  placeholder();
  let allocated=false;
  function allocateCaptures(){
    if(allocated)return;
    const next=texture(10,array);
    gl.texStorage3D(array,1+Math.floor(Math.log2(side)),gl.RGBA8,side,side,limit*6);
    if(!next||gl.getError()!==gl.NO_ERROR){
      gl.deleteTexture(next);gl.bindTexture(array,captures);
      throw Error('Sem memória para as sondas. Experimenta Light.')
    }
    gl.deleteTexture(captures);captures=next;allocated=true;
    gl.texParameteri(array,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
    for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(array,k,gl.CLAMP_TO_EDGE);
  }
  const fb=gl.createFramebuffer(),targets=[[gl.COLOR_ATTACHMENT0,gl.RGBA8],[gl.DEPTH_ATTACHMENT,gl.DEPTH_COMPONENT24]];
  function resizeCapture(){
    gl.bindFramebuffer(gl.FRAMEBUFFER,fb);
    for(const t of targets){
      const r=t[2]??=gl.createRenderbuffer();
      gl.bindRenderbuffer(gl.RENDERBUFFER,r);
      gl.renderbufferStorage(gl.RENDERBUFFER,t[1],side,side);
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER,t[0],gl.RENDERBUFFER,r)
    }
    const ok=gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE;
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    if(!ok||gl.getError()!==gl.NO_ERROR)throw Error('Erro na inicialização das sondas.')
  }
  resizeCapture();
  const transport=createTransport(gl,{...assets.occluders,area:initial.area,sun:initial.sun},invalidateScene);
  // Only an explicitly enabled hybrid session prepares the static graph.
  // Preparation runs off the main thread and never publishes a correction.
  function prime(){
    if(!enabled)return;
    const prepare=()=>{if(enabled&&!modified())transport.warm()};
    if(typeof requestIdleCallback==='function')requestIdleCallback(prepare,{timeout:1200});
    else if(typeof setTimeout==='function')setTimeout(prepare,250)
  }
  prime();
  function modified(){return !!(transforms.size||edits)}
  function running(){return enabled&&modified()&&transport.pending()}
  function applied(){return enabled&&!editing&&!stale&&modified()&&!transport.pending()&&transport.active()}
  function solve(){
    const objects=Array.from(transforms,([i,t])=>[i,{p:t.p,matrix:t.matrix,normal:t.normal,hidden:t.hidden,pivot:init.assets[i].p}]);
    const key=modified()?json([objects,deltas]):'';
    stale=key!==lastJob;
    if(!stale||(!enabled&&key))return;
    lastJob=key;stale=false;
    transport.schedule(objects,deltas)
  }
  function select(value){
    if(editing||value===enabled)return;
    enabled=value;prime();
    if(modified()){solve();clearCaptures();upload()}
    invalidateScene()
  }
  function status(){
    const state=editing?'preview':!enabled?'off':!modified()?'baked':running()?'pending':applied()?'active':'partial';
    return {state,enabled,modified:modified(),remaining:queue.size+Number(!!active),
      captured:captured.size,custom,detail:transport.status(),revision}
  }
  function upload(defer=false){
    dirty=false;
    edits=0;data.fill(0);deltas=[];
    const put=(q,sign)=>{
      deltas.push({q,sign});
      const area=4*norm(q.u)*norm(q.v);
      data.set([...q.p,area,...unit(q.normal),Math.max(norm(q.u),norm(q.v)),...mul(q.radiance,q.gain*sign),14,...q.u,0,...q.v,0],20*(24+edits++))
    };
    for(const q of init.lights){
      const current=state.lights.find(x=>x.source===q.source);
      if(json(current)!==json(q)){put(q,-1);if(current)put(current,1)}
    }
    for(const q of state.lights)if(q.source<0)put(q,1);
    state.lights.forEach((q,i)=>data.set([...q.p,0,...unit(q.normal),0,...mul(q.radiance,q.gain),0,...q.u,0,...q.v,0],20*(72+i)));
    state.probes.forEach((q,i)=>data.set([...q.p,q.radius,...q.lo,q.source,...q.hi,captured.get(i)??-1],20*i));
    custom=initial.customCount!=null||json(state.probes)!==json(init.probes);
    if(defer)return;
    setUnit(9);gl.texSubImage2D(tex,0,0,0,5,96,gl.RGBA,gl.FLOAT,data);invalidateScene()
  }
  function bind(u,stage){
    transport.bind(u);gl.uniform1i(u.sourceCount,state.lights.length);
    gl.uniform1i(u.restFace,scratch?14:2);
    if(stage===4)gl.uniform2i(u.restOffset,tile%12*side,Math.floor(tile/12)*side);
    gl.uniform1i(u.deltaCount,edits);
    gl.uniform1i(u.captureMode,stage);gl.uniform1f(u.curve,initial.curve||1);
    gl.uniform1i(u.rig,9);gl.uniform1i(u.captures,10);gl.uniform1i(u.finishMap,8);
    gl.uniform1i(u.liveCount,state.probes.length);gl.uniform1i(u.editCount,applied()?0:edits);
    gl.uniform1i(u.customField,Number(custom));gl.uniform1i(u.useCaptures,Number(!editing&&captured.size>0))
  }
  function preview(index){
    editing=true;
    if(index!==undefined)rebuild(index);
    else dirty=true;
    invalidateScene()
  }
  function flush(){if(dirty)upload()}
  // Commit absolute edits and invalidate every probe whose support intersects
  // the original or current extents. Discard partial cube faces on a new edit.
  function commit(){
    editing=false;
    state.assets.forEach((_,i)=>rebuild(i));
    upload(true);solve();clearCaptures();upload()
  }
  function restore(snapshot){Object.assign(state,snapshot);commit()}
  function schedule(i){
    if(!state.probes[i])return;
    if(active?.i===i)active=null;
    // A manual refresh must not expose a partly overwritten cube.
    if(captured.delete(i))upload();
    ready.delete(i);queue.add(i);invalidateScene()
  }
  function affected(points,extra=0){
    state.probes.forEach((q,i)=>{if(points.some(p=>norm(sub(q.p,p))<=q.radius+2+extra))schedule(i)})
  }
  function clearCaptures(){
    captured.clear();ready.clear();queue.clear();active=null;
    state.probes.forEach((q,i)=>{
      if(q.source<0||norm(sub(q.p,init.probes[q.source].p))>.00001)schedule(i)
    });
    for(const [i,t] of transforms)affected([t.p,init.assets[i].p],Math.max(t.radius,assets.draws[i][5]));
    if(edits)affected(deltas.map(({q})=>q.p))
  }
  function next(){
    if(editing||running())return null;
    if(!active){
      const i=queue.values().next().value;
      if(i===undefined)return null;
      queue.delete(i);active={i,f:0}
    }
    const {i,f}=active,[F,R,U]=faces[f];
    const probe=state.probes[i];
    const relative=applied()&&probe.source>=0&&norm(sub(probe.p,init.probes[probe.source].p))<=.00001;
    const stage=relative?(transforms.size?4:2):1;
    tile=probe.source*6+f;
    return {i,f,F,R,U,eye:probe.p,stage,needsRest:stage===4&&!cached.has(tile)}
  }
  function begin(){gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.viewport(0,0,side,side)}
  // Immutable rest faces are keyed by original probe, not the current row.
  // The most expensive second pass is paid once per face and bake resolution.
  const cached=new Set();
  let scratch=null,tile=-1;
  function atlasChanged(next=side){
    if(side!==next){
      side=next;
      if(scratch)gl.deleteTexture(scratch);
      scratch=null;
      if(allocated){gl.deleteTexture(captures);allocated=false;placeholder()}
      resizeCapture()
    }
    cached.clear();
    if(modified()||custom||captured.size||active){clearCaptures();upload()}
  }
  function storeRest(){
    if(!scratch){
      scratch=texture(14,tex);
      gl.texStorage2D(tex,1,gl.RGBA8,12*side,12*side);
      if(!scratch||gl.getError()!==gl.NO_ERROR)throw Error('Memória insuficiente para o reflexo de referência.');
      gl.texParameteri(tex,gl.TEXTURE_MIN_FILTER,gl.NEAREST)
    }
    setUnit(14);
    gl.copyTexSubImage2D(tex,0,tile%12*side,Math.floor(tile/12)*side,0,0,side,side);
    cached.add(tile)
  }
  function end({i,f,stage}){
    allocateCaptures();setUnit(10);gl.copyTexSubImage3D(array,0,0,0,i*6+f,0,0,side,side);
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    if(++active.f===6){
      ready.set(i,i+(stage>1?limit:0));active=null;
      // Present whole revisions together. Mip generation touches every face.
      if(!queue.size){
        gl.generateMipmap(array);
        for(const [id,layer] of ready)captured.set(id,layer);
        ready.clear();upload()
      }
      return true
    }
    return false
  }
  upload();
  return {init,state,transforms,select,status,applied,commit,restore,preview,flush,schedule,bind,next,begin,storeRest,end,atlasChanged}
}
