// Deterministic control tests with fake DOM and GPU. Use tests/render.py for actual GLES.
const fs=require('fs'),assert=require('assert'),vm=require('vm');
async function test(name){
  const html=fs.readFileSync('dist/'+name+'.html','utf8');
  const assets=JSON.parse(html.split('Object.assign(assets,')[1].split(');\n')[0]);
  assets.title=name;assets.views=[{label:'A'}];
  assets.draws=assets.catalog.map(()=>[0,3,0,3,0,1,null,0]);
  const noop=()=>{},els={},attrs={};
  const make=()=>({hidden:false,lastChild:{},style:{setProperty:noop},classList:{toggle:noop,contains:()=>false},children:[],
    add(x){this.children.push(x)},append(...x){this.children.push(...x);for(const c of x)if(c.id)els[c.id]=c},
    replaceChildren(){this.children=[]},setAttribute(k,v){this[k]=v},setPointerCapture:noop,animate:noop,blur:noop,addEventListener:noop});
  for(const [,id] of html.matchAll(/ id="([^"]+)"/g))els[id]=make();
  const el=id=>{assert(els[id],id);return els[id]};
  el('vision').hidden=true;
  const gl=new Proxy({getError:()=>0,NO_ERROR:0,checkFramebufferStatus:()=>1,FRAMEBUFFER_COMPLETE:1,
    uniform1i(k,v){attrs[k]=v}}, {get:(t,k)=>t[k]??noop});
  const context={assets,document:{body:make(),createElement:make},Option:class{},innerWidth:390,innerHeight:800,
    el,clamp:(x,a,b)=>Math.max(a,Math.min(b,x)),binary:noop,setTimeout};
  vm.runInNewContext(fs.readFileSync('core/gizmo.js','utf8')+'\n'+fs.readFileSync('core/visor.js','utf8'),vm.createContext(context));
  let pending=null;const visor=context.createVisor({profile:()=>'medium',pick:(...args)=>pending=args,canvas:make(),gl,invalidate:noop,ready:()=>true,stop:noop,
    camera:()=>({p:{x:0,y:0,z:1,a:0,b:0},scale:[1.6,.8],shift:[0,0]}),layer:async()=>true});
  const click=id=>el(id).onclick();
  const inspect=()=>{visor.bind(new Proxy({},{get:(_,k)=>k}),null,null);return attrs};
  const drain=()=>{let f,n=0;while(f=visor.next()){visor.begin();visor.end(f);assert(++n<=144)}return n};
  await click('scanOpen');assert(!el('vision').hidden);
  for(let i=0;i<=6;i++){await click('ch'+i);assert.equal(inspect().scan,i)}
  await click('ch0');click('assetsTab');
  const target=assets.catalog.findIndex(r=>Object.keys(r.slots).length>2);
  visor.hit(target,+Object.keys(assets.catalog[target].slots)[1]);
  assert.equal(el('slots').children.length,Object.keys(assets.catalog[target].slots).length);
  assert.equal(el('slots').children[1]['aria-pressed'],'true');
  const math=context.transformMath(),near=(a,b)=>assert(Math.abs(a-b)<1e-6,a+' ≠ '+b);
  // Delayed automatic selection must sample once, even if the camera stays idle.
  click('pin');visor.tick(10);visor.tick(50);assert(!pending);visor.tick(108);
  assert.deepEqual(pending,[195,400,7,true]);pending=null;
  const mat=+Object.keys(assets.catalog[target].slots)[0];
  visor.read({scan:7,auto:true},[target+1,0,mat,255]);
  assert.equal(el('vTitle').textContent,assets.catalog[target].label);
  assert.equal(el('tagText').textContent,assets.catalog[target].slots[mat]);
  visor.tick(500);assert(!pending);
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
  field(0,1);assert.equal(visor.transforms.get(target).p[0],1);assert.equal(el('pin')['aria-pressed'],'true');
  visor.read({scan:7,auto:true},[0,0,0,0]);assert.equal(el('vTitle').textContent,assets.catalog[target].label);
  click('turn');field(2,90);click('stretch');field(0,2);
  let result=visor.transforms.get(target);
  near(result.matrix[1],2);near(result.normal[1],.5);near(result.radius,2);
  field(0,-1);near(visor.transforms.get(target).matrix[1],2);
  drag(3,155,200,250,200);assert(visor.transforms.get(target).radius>2);
  click('undoRig');near(visor.transforms.get(target).radius,2);
  click('turn');visor.draw();assert(el('wire').innerHTML.includes('pointer-events:stroke'));
  const before=JSON.stringify(visor.exportRig().objects);
  drag(1,360,305,240,220,true);assert.equal(JSON.stringify(visor.exportRig().objects),before);
  drag(1,360,305,240,220);assert.notEqual(JSON.stringify(visor.exportRig().objects),before);
  click('undoRig');click('translate');click('snap');drag(0,150,250,190,250);click('snap');
  near(visor.transforms.get(target).p[0],1.4);
  const saved=JSON.parse(JSON.stringify(visor.exportRig()));assert.equal(saved.version,2);assert.equal(saved.objects.length,1);
  click('resetRig');assert(!visor.transforms.size);
  const load=r=>el('loadRig').onchange({target:{files:[{size:300,text:async()=>JSON.stringify(r)}]}});
  await load(saved);assert.equal(visor.transforms.size,1);assert.deepEqual(visor.exportRig().objects,saved.objects);
  const invalid=JSON.parse(JSON.stringify(saved));invalid.objects[0].scale[1]=0;
  await load(invalid);assert.deepEqual(visor.exportRig().objects,saved.objects);
  await load({...saved,version:1});assert.equal(visor.transforms.size,0);
  const angle=[13,-49,82],out=math.euler(math.rotation(angle));angle.forEach((a,i)=>near(out[i],a));
  await click('probesTab');assert.equal(inspect().scan,6);assert.equal(inspect().customField,0);
  visor.tick(700);visor.tick(900);assert.equal(pending[2],8);
  visor.read({scan:8},[0,128,2,128]);assert(el('share').textContent.includes('25,0'));
  click('dominant');assert.equal(inspect().focusID,1);
  visor.read({scan:8},[0,0,255,1]);assert.equal(el('share').textContent,'Panorama local');
  click('stretch');field(0,1.25);near(visor.exportRig().probes[1].radius,1.25);
  assert.equal(inspect().customField,1);click('resetRig');
  await click('lightsTab');click('add');
  click('turn');field(2,90);
  const lamp=()=>visor.exportRig().lights.at(-1);
  assert(Math.abs(lamp().normal[0])>.99);
  click('stretch');field(0,2.5);field(1,.2);
  near(Math.hypot(...lamp().u),1.25);near(Math.hypot(...lamp().v),.1);
  click('aimLight');assert.equal(pending[2],9);
  visor.read({scan:9},[184,11,0,255],[0,0]);near(lamp().normal[1],1);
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
    for(let j=0;j<n;j++)click('deleteRig');
    assert(el('editFields').hidden);visor.draw();
    if(key==='probes')assert.equal(inspect().liveCount,0);
    else assert.equal(inspect().editCount,assets.lighting.area.length);
    click('undoRig');assert(!el('editFields').hidden);
    click('resetRig');assert.equal(inspect().editCount,0);assert.equal(inspect().liveCount,assets.lighting.probes.length)
  }
  await click('vExit');assert(el('vision').hidden);console.log(name,'PASS')
}
(async()=>{for(const n of ['Casa','Aurea'])await test(n)})().catch(e=>{console.error(e);process.exit(1)})
