// Allocation lifetimes and failure paths. A strict GL double records handles,
// indices and ownership only. Pixel parity is checked in browser_memory.py.
const assert=require('node:assert/strict'),fs=require('node:fs');
const {createEngine}=require('../runtime/engine.mjs');
const {createSession}=require('../runtime/session.mjs');
const {createTransport}=require('../runtime/lighting/transport.mjs');
const {createAllocations}=require('../runtime/renderer/webgl2/allocations.mjs');
const {createLightTextures}=require('../runtime/renderer/webgl2/lighting.mjs');
const {binary}=require('../runtime/resources/binary.mjs');
const {createResources}=require('../player/resources.mjs');
const {projectionFor}=require('../runtime/camera.mjs');
const noop=()=>{};
function context(){
  let serial=64;
  const live=new Set(),bindings=new Map(),log={alloc:0,peak:0,activity:0,binds:0,draws:0};
  const gl=new Proxy({
    NO_ERROR:0,FRAMEBUFFER_COMPLETE:1,TEXTURE0:0,TEXTURE1:1,TEXTURE7:7,unit:0,getParameter:()=>8192,
    getError(){const error=this.error??0;this.error=0;return error},error:0,
    checkFramebufferStatus:()=>1,getShaderParameter:()=>true,getProgramParameter:()=>true,
    useProgram(h){assert(!h||live.has(h))},getUniformLocation:(_,k)=>k,
    activeTexture(i){log.activity++;this.unit=i},
    bindVertexArray(h){if(h){assert(live.has(h));log.binds++}},
    drawElements(){log.draws++},
    bindTexture(t,h){assert(!h||live.has(h));bindings.set(this.unit,h)},
    texImage2D(){if(log.bad===this.unit)throw Error('upload failure')},
    texSubImage3D(){if(log.bad===this.unit)throw Error('array failure');if(this.unit===13)log.update++},
    texImage3D(){if(this.unit===13)log.alloc++},
    texStorage3D(_,levels,format,w,h,layers){bindings.get(this.unit).shape=[w,h,layers,levels]},
    texStorage2D(_,levels,format,w,h){bindings.get(this.unit).shape=[w,h]},
    copyTexSubImage3D(t,l,x,y,z,a,b,w,h){
      const [W,H,Z]=bindings.get(this.unit).shape;
      assert(x+w<=W&&y+h<=H&&z<Z)
    },
    copyTexSubImage2D(t,l,x,y,a,b,w,h){
      const [W,H]=bindings.get(this.unit).shape;assert(x+w<=W&&y+h<=H)
    },
    fenceSync:()=>gl.createSync(),clientWaitSync:()=>1
  },{get(o,k){
    if(k in o)return o[k];
    if(k.startsWith('create'))return ()=>{
      const kind=k.slice(6);
      if(log.fail===kind)return null;
      const h={kind};live.add(h);log.peak=Math.max(log.peak,live.size);return h
    };
    if(k.startsWith('delete'))return h=>{assert.equal(h.kind,k.slice(6));assert(live.delete(h),'double free')};
    if(k===k.toUpperCase())return o[k]=++serial;
    return noop
  }});
  log.update=0;
  return {gl,live,log,bindings}
}
function loader(){
  let pending=0,late,delay=false;
  return {
    set delay(value){delay=value},get pending(){return pending},get late(){return late},
    readPart:async([file])=>JSON.parse(fs.readFileSync('dist/parts/'+file,'utf8').slice('document.currentScript.payload='.length).trim().slice(0,-1)),
    async decode(){
      pending++;
      if(delay)return new Promise(resolve=>{late=()=>resolve({})});
      assert.equal(pending,1);return {}
    },
    release(){assert.equal(--pending,0)}
  }
}
function workerSafety(data){
  let w,stopped=0,installed=0,cleared=0,schedules=0;
  const port={clear(){cleared++},publish(){installed++}};
  const launch=()=>w={terminate(){stopped++},postMessage(job){if(job.id&&++schedules===2)throw Error('queue failure')}};
  const send=t=>t.schedule([[0,{hidden:true}]],[]);
  const t=createTransport(port,{},noop,launch);
  send(t);send(t);w.onmessage({data:{id:1}});
  assert(t.status().failed&&!t.pending());assert.equal(stopped,1);
  const b=createTransport(port,{},noop,launch);
  send(b);const late=w.onmessage;assert(b.park());
  send(b);late({data:{id:1}});assert(b.pending());
  w.onmessageerror();assert(b.status().failed&&!b.pending());
  b.dispose();b.dispose();b.warm();send(b);late({data:{id:1}});
  assert.equal(installed,0);assert(cleared>0);assert.equal(stopped,3);
  const output={field:port,finish:noop,upload:noop};
  const scene=createSession(data,output,noop,false,launch);
  scene.controls.setHybrid(true);scene.controls.scene.remove('assets',0);
  assert(scene.controls.status().detail.pending);
  const stale=w.onmessage;
  scene.controls.setHybrid(false);scene.controls.setHybrid(true);
  stale({data:{id:1,rgb:new Float32Array(4)}});assert.equal(installed,0);
  assert.equal(scene.controls.status().state,'pending');
  const staleAgain=w.onmessage;
  scene.lighting.dispose();staleAgain({data:{id:2,rgb:new Float32Array(4)}});
  assert.equal(installed,0);assert.equal(stopped,5);
  const original=global.setTimeout;let timers=0;
  try{
    global.setTimeout=()=>{timers++;return 1};
    assert.throws(()=>createSession({...data,frame:{origin:[1]}},output,noop,true,launch),/frame/);
    assert.equal(timers,0)
  }finally{global.setTimeout=original}
}
function probes(data){
  const {gl,bindings,live,log}=context(),gpu=createAllocations(gl);
  const out=createLightTextures(gl,data,96,gpu),original=data.lighting.probes.length;
  for(const count of [original,24,1,0,7,23,original]){
    out.upload({probes:Array.from({length:count},()=>({...data.lighting.probes[0],radius:3,source:-1})),lights:[]},[],new Map());
    for(let i=0;i<count;i++)for(let f=0;f<6;f++)out.copyFace({i,f});
    if(count)assert.deepEqual(bindings.get(10).shape,[96,96,6*count,7]);
    for(let t=0;t<6*original;t++)out.storeRest(t);
    const [x,y]=bindings.get(14).shape;
    assert.equal(x*y,Math.min(12,original*6)*Math.ceil(original/2)*96**2);
    out.finish()
  }
  gl.error=1285;assert.throws(out.finish,/sondas/);
  for(let i=0;i<40;i++)out.field.publish({shape:[2,2,4],rgb:new Float32Array(64)});
  assert.equal(log.alloc,1);assert.equal(log.update,39);
  out.resize(128);out.copyFace({i:original-1,f:5});
  assert.deepEqual(bindings.get(10).shape,[128,128,original*6,8]);
  gpu.dispose();assert.equal(live.size,0)
}
async function engine(data){
  const {gl,bindings,live,log}=context(),resources=loader();
  for(const fault of ['Texture','Program','Buffer','Shader','Framebuffer','Renderbuffer',1,3]){
    log.fail=log.bad=fault;
    await assert.rejects(createEngine(gl,data,resources),/sem recursos|failure/,String(fault));
    assert.equal(live.size,0);assert.equal(resources.pending,0)
  }
  log.bad=log.fail=undefined;
  let counts=[];
  for(let pass=0;pass<3;pass++){
    const e=await createEngine(gl,data,resources);
    const timing=e.completion,all=live.size;
    gl.clientWaitSync=()=>gl.TIMEOUT_EXPIRED;
    timing.mark();timing.mark();assert.throws(timing.mark,/cheia/);
    assert.deepEqual(timing.poll(),{done:0,waiting:2});
    gl.clientWaitSync=()=>gl.ALREADY_SIGNALED;
    assert.deepEqual(timing.poll(),{done:2,waiting:0});assert.equal(live.size,all);
    timing.mark();gl.clientWaitSync=()=>gl.WAIT_FAILED;
    assert.throws(timing.poll,/medição/);timing.reset();assert.equal(live.size,all);
    gl.clientWaitSync=()=>gl.ALREADY_SIGNALED;
    const [x,y,z,a,b,...lens]=data.views[0].pose;
    const view={pose:{x,y,z,a,b},projection:projectionFor(640,416,lens)};
    log.binds=log.draws=0;
    assert(e.frame(view).drawn);assert(log.binds<log.draws);
    counts.push([log.binds,log.draws]);
    const last=[0,3,4].map(i=>bindings.get(i)),size=live.size;
    log.bad=3;await assert.rejects(e.select('light',true,true),/failure/);
    assert.equal(e.quality().mode,'medium');assert.equal(resources.pending,0);
    last.forEach((t,k)=>assert.equal(bindings.get([0,3,4][k]),t));
    assert(live.size<=size+1);log.bad=undefined;
    for(const m of ['medium','maximum','light'])for(let i=0;i<4;i++){
      await e.select(m,!!(i&1),!!(i&2));
      assert(e.frame(view).drawn);
      assert([...live].filter(h=>h.kind==='Program').length<=6)
    }
    resources.delay=true;
    const request=e.select('medium',false,false);
    assert(resources.late);timing.mark();e.dispose();e.dispose();
    const lastActive=log.activity;
    resources.late();await assert.rejects(request,/encerrada/);
    assert.equal(log.activity,lastActive);assert.equal(live.size,0);
    assert.equal(resources.pending,0);assert(!e.needsFrame());
    assert.equal(await e.select('medium'),false);assert(!e.frame(view,{dirty:true}));
    resources.delay=false
  }
  assert.deepEqual(counts[0],counts[2]);
  console.log(data.title,'VAO binds / draws',counts[0], 'GL objects still live',live.size)
}
async function codecs(){
  const bytes=Buffer.alloc(196613);for(let i=0;i<bytes.length;i++)bytes[i]=(i*73)&255;
  for(const n of [0,1,2,3,49151,49152,49153,196613]){
    const b=bytes.subarray(0,n);assert(b.equals(binary(b.toString('base64'))))
  }
  const native=Uint8Array.fromBase64;
  try{Uint8Array.fromBase64=undefined;assert(bytes.equals(binary(bytes.toString('base64'))))}
  finally{Uint8Array.fromBase64=native}
  const previous=global.document,removed=[];
  const item=file=>({parts:[[file]]});
  global.document={getElementById:id=>({remove(){removed.push(id)}})};
  try{
    createResources(null).releaseStartup({tiles:[item('only'),item('shared'),item('ref')],map:item('shared'),refs:{a:item('ref')}});
    assert.deepEqual(removed,['data-only'])
  }finally{global.document=previous}
}
(async()=>{
  await codecs();
  for(const name of ['Casa','Aurea']){
    const html=fs.readFileSync('dist/'+name+'.html','utf8');
    const data=JSON.parse(html.split('const assets=')[1].split(';\n')[0]);
    workerSafety(data);probes(data);await engine(data)
  }
  console.log('PASS: session lifetime, transfer rollback, stale jobs, late bitmap, probe limits, profile cache')
})().catch(e=>{console.error(e);process.exitCode=1})
