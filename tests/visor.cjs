// Deterministic control tests with fake DOM and GPU. Use tests/render.py for actual GLES.
const fs=require('fs'),assert=require('assert');
async function test(name){
  const html=fs.readFileSync('dist/'+name+'.html','utf8');
  const assets=JSON.parse(html.split('const assets=')[1].split(';\n')[0]);
  assets.title=name;assets.views=[{label:'A'}];
  assets.draws=assets.catalog.map(()=>[0,3,0,3,0,1,null,0]);
  const noop=()=>{},els={},attrs={};
  const make=()=>({hidden:false,lastChild:{},style:{setProperty:noop},classList:{toggle:noop,contains:()=>false},children:[],
    add(x){this.children.push(x)},append(...x){this.children.push(...x);for(const c of x)if(c.id)els[c.id]=c},
    replaceChildren(){this.children=[]},setAttribute(k,v){this[k]=v},setPointerCapture:noop,animate:noop,blur:noop,addEventListener:noop});
  for(const [,id] of html.matchAll(/ id="([^"]+)"/g))els[id]=make();
  const el=id=>{assert(els[id],id);return els[id]};
  el('vision').hidden=true;
  const gl=new Proxy({createTexture:()=>({}),getError:()=>0,NO_ERROR:0,checkFramebufferStatus:()=>1,FRAMEBUFFER_COMPLETE:1,
    uniform1i(k,v){attrs[k]=v}}, {get:(t,k)=>t[k]??noop});
  Object.assign(globalThis,{document:{body:make(),createElement:make},Option:class{},innerWidth:390,innerHeight:800});
  const {createSession}=require('../runtime/session.mjs');
  const {createLightTextures}=require('../runtime/renderer/webgl2/lighting.mjs');
  const {bindChannel,decodeSample}=require('../runtime/renderer/webgl2/diagnostics.mjs');
  const {createInspector}=require('../tools/inspector/panel.mjs');
  const {transformMath}=require('../contracts/math.mjs');
  const {openExample}=require('../player/links.mjs');
  const output=createLightTextures(gl,assets,64);
  const {lighting,controls,transforms}=createSession(assets,output,noop);
  const {scene,status,recapture}=controls;
  let pending=null;
  const visor=createInspector({el,status,scene,recapture,setGI:controls.setHybrid,place:noop,
    profile:()=>'medium',measure:()=>pending=true,cameraBusy:()=>false,viewIndex:()=>0,invalidate:noop,ready:()=>true,stop:noop,
    camera:()=>({p:{x:0,y:0,z:1,a:0,b:0},scale:[1.6,.8],shift:[0,0]}),layer:async()=>true});
  const click=id=>el(id).onclick();
  function inspect(){
    const u=new Proxy({},{get:(_,k)=>k}),{channel,probe}=visor.view();
    lighting.flush();output.bind(u,0,lighting.parameters());bindChannel(gl,u,channel,probe,false,false);
    return attrs
  }
  const drain=()=>{let f,n=0;while(f=lighting.next()){output.begin();output.copyFace(f);lighting.end(f);assert(++n<=144)}return n};
  await click('scanOpen');assert(!el('vision').hidden);
  for(let i=0;i<=7;i++){await click('ch'+i);assert.equal(inspect().scan,i)}
  await click('ch0');click('assetsTab');
  const target=assets.catalog.findIndex(r=>Object.keys(r.slots).length>2);
  const choose=i=>{el('vList').value=i;el('vList').onchange()};
  assert(el('manipulate').hidden);
  visor.tick(10);visor.tick(550);assert(!pending);
  choose(target);assert.equal(visor.outlined(),target);
  click('edges');assert.equal(visor.outlined(),-1);click('edges');
  assert.equal(el('slots').children.length,Object.keys(assets.catalog[target].slots).length);
  el('slots').children[1].onclick();assert.equal(el('slots').children[1]['aria-pressed'],'true');
  const math=transformMath(),near=(a,b)=>assert(Math.abs(a-b)<1e-6,a+' ≠ '+b);
  visor.tick(600);visor.tick(800);assert(!pending);
  function field(i,v){const a=el('axis'+i);a.value=String(v);a.onchange()}
  function drag(i,x,y,u,v,cancel=false){
    visor.draw();
    const wire=el('wire');
    assert(!wire.innerHTML.match(/NaN|undefined|Infinity/));
    wire.onpointerdown({pointerId:23,clientX:x,clientY:y,target:{closest:s=>s.includes('axis')?{dataset:{axis:i}}:null}});
    wire.onpointermove({pointerId:23,clientX:u,clientY:v});
    if(cancel)wire.onpointercancel();
    wire.onlostpointercapture({pointerId:23});
  }
  field(0,1);assert.equal(transforms.get(target).p[0],1);assert.equal(visor.outlined(),target);
  assert.equal(el('vTitle').textContent,assets.catalog[target].label);
  click('turn');field(2,90);click('stretch');field(0,2);
  let result=transforms.get(target);
  near(result.matrix[1],2);near(result.normal[1],.5);near(result.radius,2);
  field(0,-1);near(transforms.get(target).matrix[1],2);
  drag(3,155,200,250,200);assert(transforms.get(target).radius>2);
  click('undoRig');near(transforms.get(target).radius,2);
  click('turn');visor.draw();assert(el('wire').innerHTML.includes('pointer-events:stroke'));
  const before=JSON.stringify(scene.exportRig().objects);
  drag(1,360,305,240,220,true);assert.equal(JSON.stringify(scene.exportRig().objects),before);
  drag(1,360,305,240,220);assert.notEqual(JSON.stringify(scene.exportRig().objects),before);
  click('undoRig');click('translate');click('snap');drag(0,150,250,190,250);click('snap');
  near(transforms.get(target).p[0],1.4);
  const saved=JSON.parse(JSON.stringify(scene.exportRig()));assert.equal(saved.version,2);assert.equal(saved.objects.length,1);
  click('resetRig');assert(!transforms.size);
  const load=r=>el('loadRig').onchange({target:{files:[{size:300,text:async()=>JSON.stringify(r)}]}});
  await load(saved);assert.equal(transforms.size,1);assert.deepEqual(scene.exportRig().objects,saved.objects);
  const invalid=JSON.parse(JSON.stringify(saved));invalid.objects[0].scale[1]=0;
  await load(invalid);assert.deepEqual(scene.exportRig().objects,saved.objects);
  await load({...saved,version:1});assert.equal(transforms.size,0);
  const removed={...saved.objects[0],hidden:true};
  await load({...saved,objects:[removed]});assert(transforms.get(target).hidden);assert.equal(visor.outlined(),-1);
  click('resetRig');
  openExample('?view=0&edit='+encodeURIComponent(JSON.stringify({scene:assets.title,object:removed})),scene,noop,assert.fail);
  assert(transforms.get(target).hidden);
  assert.equal(lighting.status().state,'off');
  lighting.select(true);assert.equal(lighting.status().state,'partial');lighting.select(false);
  click('resetRig');
  const angle=[13,-49,82],out=math.euler(math.rotation(angle));angle.forEach((a,i)=>near(out[i],a));
  await click('probesTab');assert.equal(inspect().scan,6);assert.equal(inspect().customField,0);
  assert(el('manipulate').hidden);choose(1);visor.tick(700);visor.tick(900);assert(pending);
  visor.read(decodeSample([0,128,2,128]));assert(el('share').textContent.includes('25,0'));
  assert.equal(inspect().focusID,1);
  visor.read(decodeSample([0,0,255,1]));assert.equal(el('share').textContent,'Panorama local');
  click('stretch');field(0,1.25);near(scene.exportRig().probes[1].radius,1.25);
  assert.equal(inspect().customField,1);click('resetRig');
  await click('lightsTab');click('add');
  click('turn');field(2,90);
  const lamp=()=>scene.exportRig().lights.at(-1);
  assert(Math.abs(lamp().normal[0])>.99);
  click('stretch');field(0,2.5);field(1,.2);
  near(Math.hypot(...lamp().u),1.25);near(Math.hypot(...lamp().v),.1);
  assert(el('vList').value>=0);
  const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
  near(dot(lamp().normal,lamp().u),0);near(dot(lamp().normal,lamp().v),0);
  near(dot(lamp().u,lamp().v),0);
  drain();assert.equal(inspect().customField,0);assert.equal(inspect().useCaptures,1);
  click('resetRig');click('translate');
  for(const key of ['probes','lights']){
    await click(key+'Tab');click('add');visor.draw();
    const wire=el('wire');assert(wire.innerHTML.includes('data-axis'));
    if(key==='probes')assert.equal(drain(),6);
    const old=el('axis0').value;
    wire.onpointerdown({pointerId:1,clientX:0,clientY:0,target:{closest:s=>s.includes('axis')?{dataset:{axis:0}}:null}});
    wire.onpointermove({pointerId:1,clientX:40,clientY:0});wire.onlostpointercapture({pointerId:1});
    assert.notEqual(el('axis0').value,old);drain();
    if(key==='lights')assert.equal(inspect().editCount,1);
    click('undoRig');assert.equal(el('axis0').value,old);click('redoRig');
    const n=el('vList').children.length;
    for(let j=0;j<n;j++){choose(0);click('deleteRig')}
    assert(el('editFields').hidden);visor.draw();
    if(key==='probes')assert.equal(inspect().liveCount,0);
    else assert.equal(inspect().editCount,assets.lighting.area.length);
    click('undoRig');choose(0);assert(!el('editFields').hidden);
    click('resetRig');assert.equal(inspect().editCount,0);assert.equal(inspect().liveCount,assets.lighting.probes.length)
  }
  await click('vExit');assert(el('vision').hidden);console.log(name,'PASS')
}
(async()=>{for(const n of ['Casa','Aurea'])await test(n)})().catch(e=>{console.error(e);process.exit(1)})
