'use strict';
// Exercise native modules without a browser, package script, player or inspector.
const fs=require('node:fs'),assert=require('node:assert/strict');
const {createEngine}=require('../runtime/engine.mjs');
const {projectionFor}=require('../runtime/camera.mjs');
const {createScene}=require('../runtime/scene/state.mjs');
const {createSession}=require('../runtime/session.mjs');
const {decodeSample}=require('../runtime/renderer/webgl2/diagnostics.mjs');
const noop=()=>{};

function revisions(data){
  const {commands:s,model}=createScene(data),base=s.snapshot(),file=s.exportRig();
  assert.equal(s.model,undefined);assert.equal(s.transforms,undefined);
  assert.throws(()=>{base.assets[0].p[0]=100},TypeError);
  assert.throws(()=>{s.catalog[0].label='other'},TypeError);
  assert.throws(()=>{s.snapshot().probes.pop()},TypeError);
  const i=0,slot=Object.keys(s.catalog[i].slots)[0],m=s.material(i,slot);
  if(m){const rough=m.rough;m.rough=9;assert.equal(s.material(i,slot).rough,rough)}
  const p=[.5,1,1.2];
  s.preview('assets',0,'position',p);p[0]=22;
  assert.equal(model.transforms.get(0).p[0],.5);
  assert.strictEqual(s.snapshot().lights,base.lights);
  assert.strictEqual(s.snapshot().assets[1],base.assets[1]);
  assert.throws(()=>s.remove('probes',0));s.cancel();
  assert.strictEqual(s.snapshot(),base);assert.equal(model.transforms.size,0);
  assert.throws(()=>s.preview('assets',0,'position',[1,NaN,3]));
  assert.throws(()=>s.preview('assets',0,'gain',1));
  assert.throws(()=>s.preview('probes',0,'rotation',[1,2,3]));
  assert(!s.history().undo);
  s.remove('assets',1);
  const rig=s.exportRig();
  assert(rig.objects[0].hidden);s.undo();assert.deepEqual(s.exportRig(),file);
  s.redo();assert.deepEqual(s.exportRig(),rig);s.reset();s.importRig(rig);
  rig.objects[0].p[0]=999;rig.lights[0].p[0]+=123;
  assert(s.snapshot().assets[1].p[0]!==999);
  assert.deepEqual(s.snapshot().lights,base.lights);
  const good=s.exportRig();
  const invalid=[
    r=>r.scene+='?',r=>r.version=0,r=>r.objects[0].name='?',r=>r.objects[0].hidden=1,
    r=>r.objects[0].scale[0]=0,r=>r.objects[0].pivot[0]++,r=>r.objects.push(r.objects[0]),
    r=>r.probes[0].source=500,r=>r.probes[0].lo=r.probes[0].hi,r=>r.probes[0].radius=-1,
    r=>r.lights.push(r.lights[0]),r=>r.lights[0].gain=Infinity,r=>r.lights[0].u=r.lights[0].v,
    r=>r.lights[0].normal=[0,0,0],r=>r.lights[0].radiance[0]=-1
  ];
  for(const mutate of invalid){
    const copy=structuredClone(good),prior=s.snapshot(),h=s.history();mutate(copy);
    assert.throws(()=>s.importRig(copy));assert.strictEqual(s.snapshot(),prior);assert.deepEqual(s.history(),h)
  }
  s.reset();
  for(let n=1;n<=60;n++){s.preview('assets',0,'position',[n,1,2]);s.commit()}
  for(let n=0;n<40;n++)s.undo();
  assert.equal(s.snapshot().assets[0].p[0],20);assert(!s.history().undo);s.redo();
  s.remove('assets',1);assert(!s.history().redo);
  const camera={eye:[1,2,3],F:[0,1,0],R:[1,0,0],U:[0,0,1],shift:[0,0],scale:[1,1]};
  for(const group of ['probes','lights']){
    while(s.snapshot()[group].length<s.limit)s.add(group,camera);
    assert.throws(()=>s.add(group,camera));
    while(s.snapshot()[group].length)s.remove(group,0);
    assert.throws(()=>s.remove(group,0));s.reset()
  }
  assert.deepEqual(s.exportRig(),file);
  const other=s.exportRig();other.lights[0].lo=[1,2,3];s.importRig(other);
  assert.deepEqual(s.exportRig(),file);
  // No GL context exists on this path, including the dispatch of a complete job.
  let uploads=0,job,worker;
  const out={upload:()=>uploads++,field:{clear:noop,publish:noop},finish:noop};
  const {controls}=createSession(data,out,noop,false,()=>worker={postMessage:x=>{if(x.id)job=x}});
  controls.setHybrid(true);controls.scene.preview('lights',0,'gain',0);controls.scene.commit();
  assert.equal(controls.status().state,'pending');assert.equal(job.lights.length,2);
  assert(job.lights[0].sign===-1&&job.lights[1].sign===1);assert.equal(uploads,2);
  worker.onmessage({data:{id:job.id,rgb:new Float32Array(16)}});
  assert.equal(controls.status().state,'active');
  assert.deepEqual(s.exportRig(),file,'different sessions must not share state')
}

async function engineTest(name){
  const html=fs.readFileSync('dist/'+name+'.html','utf8');
  const data=JSON.parse(html.split('const assets=')[1].split(';\n')[0]);
  revisions(data);
  let draws=0,fault=false,decodes=0;
  const gl=new Proxy({
    getError:()=>0,NO_ERROR:0,checkFramebufferStatus:()=>1,FRAMEBUFFER_COMPLETE:1,
    getParameter:()=>8192,createTexture:()=>({}),createVertexArray:()=>({}),createProgram:()=>({}),
    getShaderParameter:()=>true,getProgramParameter:()=>true,drawElements:()=>draws++,
    readPixels:(x,y,w,h,format,type,result)=>result.set([0,128,3,255])
  },{get:(o,k)=>o[k]??(k===k.toUpperCase()?1:noop)});
  const resources={
    async readPart([file]){return JSON.parse(fs.readFileSync('dist/'+data.folder+file,'utf8').slice('document.currentScript.payload='.length).trim().slice(0,-1))},
    async decode(){if(++decodes===fault)throw Error('decoder fault');return {}}
  };
  const freeze=o=>{
    if(o&&typeof o==='object'&&!Object.isFrozen(o)){
      for(const v of Object.values(o))freeze(v);
      Object.freeze(o)
    }
  };
  freeze(data);
  await assert.rejects(createEngine(gl,{assetVersion:2},resources),/incompatível/);
  const engine=await createEngine(gl,data,resources);
  const peer=await createEngine(gl,{...data,frame:{origin:[120,-240,3.4],yaw:48}},resources);
  const [x,y,z,a,b,...lens]=data.views[0].pose;
  const view={pose:{x,y,z,a,b},projection:projectionFor(480,320,lens)};
  assert(engine.frame(view).drawn&&draws>0);
  const beforeWorld=draws;
  assert(peer.frameWorld({...view,pose:peer.space.worldPose(view.pose)}).drawn);
  assert.equal(draws-beforeWorld,beforeWorld,'World frame changed the visible draw list');
  const initialPeer=peer.controls.scene.snapshot();
  const start=draws;for(let k=0;k<500;k++)assert.equal(engine.frame(view),undefined);
  assert.equal(draws,start);
  const sample=engine.frame(view,{measure:true}).sample;
  assert.deepEqual(sample,decodeSample([0,128,3,255]));
  const q=engine.quality();fault=decodes+2;
  await assert.rejects(engine.select('light',true,true,'direct'),/decoder fault/);
  assert.strictEqual(engine.quality(),q);
  assert(engine.frame(view,{dirty:true}).drawn);
  fault=false;
  for(const mode of ['medium','maximum','light'])for(const compact of [false,true])for(const adaptive of [false,true]){
    const request=engine.select(mode,compact,adaptive,'total');
    assert.equal(await engine.select(mode,compact,adaptive,'direct'),false);
    assert(await request);
    assert.deepEqual(engine.quality(),{mode,compact,adaptive,component:'total'});
    assert(engine.frame(view).drawn)
  }
  const {scene,status}=engine.controls;
  scene.preview('assets',0,'position',[.5,2,1]);assert(engine.frame(view).drawn);
  assert.equal(status().state,'preview');scene.cancel();assert.equal(status().state,'off');
  scene.remove('assets',0);
  assert.equal(peer.controls.scene.snapshot(),initialPeer);
  assert(!peer.controls.scene.snapshot().assets[0].hidden);
  assert(!peer.controls.scene.history().undo);
  assert.equal(peer.quality().mode,'medium');
  peer.verify();
  engine.verify();console.log(name,'PASS: immutable scene, history, invalid rigs, session isolation, 12 profiles, rollback, 500 idle ticks')
}
(async()=>{for(const name of ['Casa','Aurea'])await engineTest(name)})().catch(e=>{console.error(e);process.exitCode=1});
