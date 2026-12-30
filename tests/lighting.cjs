// The menu and lighting model must work without loading the visor.
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const read=p=>fs.readFileSync(p,'utf8');
const menu=read('index.html');
for(const search of ['','?gi=hybrid','?gi=unexpected']){
  const links=Array.from(menu.matchAll(/class="scene" href="([^"]+)"/g),m=>new URL(m[1],'https://example.test/'));
  const buttons={};let key;
  assert.deepEqual(links.map(l=>l.pathname),['/dist/Casa.html','/dist/Aurea.html']);
  vm.runInNewContext(menu.split('<script>')[1].split('</script>')[0],{
    URLSearchParams,addEventListener:(event,fn)=>{if(event==='keydown')key=fn},location:{search},document:{
      getElementById:id=>buttons[id]={getAttribute(k){return this[k]},setAttribute(k,v){this[k]=v}},
      querySelectorAll:s=>{assert.equal(s,'a.scene');return links}
    }
  });
  function check(on){
    assert.equal(buttons.hybrid['aria-pressed'],String(on));
    assert.equal(buttons.pre['aria-pressed'],String(!on));
    for(const link of links){
      assert.equal(link.search,on?'?gi=hybrid':'');
      assert.equal(link.hash,'#menu')
    }
  }
  check(search==='?gi=hybrid');
  buttons.hybrid.onclick();check(true);buttons.pre.onclick();check(false);key({code:'KeyB'});check(true)
}
const noop=()=>{},sent=[],writes=[],offsets=[];
let worker,mips=0;
const gl=new Proxy({
  FRAMEBUFFER_COMPLETE:1,NO_ERROR:0,checkFramebufferStatus:()=>1,getError:()=>0,
  createTexture:()=>({}),generateMipmap:()=>mips++,
  copyTexSubImage2D:(_,level,x,y)=>writes.push([x,y]),
  uniform2i:(key,x,y)=>offsets.push([x,y])
},{get:(obj,key)=>obj[key]??noop});
const {createSession}=require('../runtime/session.mjs');
const {createLightTextures}=require('../runtime/renderer/webgl2/lighting.mjs');
class TestWorker{
  constructor(){worker=this}
  postMessage(d){if(!d.config)sent.push(d.id)}
  terminate(){}
}
const scene={
  draws:[[0,3,0,0,0,1]],occluders:{origin:[0,0,0],cell:1},
  lighting:{
    area:[{p:[0,0,2],u:[1,0,0],v:[0,1,0],normal:[0,0,-1],radiance:[1,1,1]}],
    probes:[{p:[0,0,1],lo:[-2,-2,0],hi:[2,2,3]}]
  }
};
Object.assign(scene,{title:'test',catalog:[{label:'unit',slots:{}}],views:[],surfaceData:''});
const output=createLightTextures(gl,scene,64);
const {lighting:model,controls}=createSession(scene,output,noop,false,()=>new TestWorker());
const commands=controls.scene;
const phase=x=>assert.equal(model.status().state,x);
const done=id=>worker.onmessage({data:{id,rgb:new Float32Array(16),shape:[1,1,4]}});
const move=x=>{commands.preview('assets',0,'position',[x,0,0]);phase('preview');assert(!model.next());commands.commit()};
const reset=()=>commands.reset();
function capture(stage,rest){
  const before=mips;
  for(let i=0;i<6;i++){
    const face=model.next();
    assert.equal(face.stage,stage);assert.equal(face.needsRest,rest);
    if(rest){output.storeRest(face.tile);model.rememberRest(face.tile)}
    output.bind({},stage,model.parameters());output.copyFace(face);model.end(face);
    if(i<5)assert.equal(mips,before)
  }
  assert.equal(mips,before+1);
  assert.equal(model.next(),null);assert.equal(model.status().remaining,0);
}
phase('off');move(.2);phase('off');assert.equal(worker,undefined);reset();
model.select(true);phase('baked');assert.equal(worker,undefined);
move(.2);phase('pending');move(.3);move(.4);
assert.deepEqual(sent,[1]);assert.equal(model.next(),null);
done(1);phase('pending');assert.deepEqual(sent,[1,3]);done(3);phase('active');
capture(4,true);assert.deepEqual(offsets,writes);
move(.5);done(4);capture(4,false);assert.equal(writes.length,6);
model.atlasChanged();capture(4,true);assert.equal(writes.length,12);
model.select(false);phase('off');capture(1,false);
model.select(true);phase('active');capture(4,false);assert.equal(sent.length,3);
reset();phase('baked');commands.preview('lights',0,'gain',.2);commands.commit();phase('pending');
done(sent.at(-1));phase('active');capture(2,false);
move(.1);phase('pending');const last=sent.at(-1);reset();done(last);phase('baked');assert.equal(model.next(),null);
move(.6);worker.onerror();phase('partial');assert(!model.applied());
model.select(false);phase('off');
console.log('PASS: both launch links, default, drag, cancellation, cache, revisions, GI failure and recovery to pre');
const {touchesFace}=require('../contracts/capture.mjs');
const face={eye:[1,-5,3],F:[1,0,0],R:[0,-1,0],U:[0,0,1]};
assert(touchesFace(face,1,-5,3,0));
assert(touchesFace(face,5,-1,7,0));
assert(touchesFace(face,5,.41,3,1));
assert(!touchesFace(face,5,.42,3,1));
assert(!touchesFace(face,-.1,-5,3,1));
assert(!touchesFace(face,5,-5,-3,1));
// A narrow caster moves between opposite faces, then across a cube seam.
// Hiding it must account for the old silhouette but not the hidden bounds.
for(const [p,hide,stages] of [
  [[-3,0,1],false,[4,4,2,2,2,2]],
  [[-3,0,1],true,[4,2,2,2,2,2]],
  [[0,2,3],false,[4,2,4,2,4,2]]
]){
  const data={...scene,draws:[[0,3,3,0,1,.08]]};
  const {lighting,controls}=createSession(data,createLightTextures(gl,data,64),noop,true,()=>new TestWorker());
  const rig=controls.scene.exportRig();
  rig.objects=[{name:'unit',pivot:[3,0,1],p,scale:[1,1,1],rotation:[0,0,0],...(hide?{hidden:true}:{})}];
  controls.scene.importRig(rig);
  done(sent.at(-1));
  for(const stage of stages){
    const f=lighting.next();
    assert.equal(f.stage,stage);
    assert.equal(f.needsRest,stage===4);
    lighting.end(f)
  }
  assert.equal(lighting.next(),null)
}
console.log('PASS: opposite faces, removal and cube seam')
