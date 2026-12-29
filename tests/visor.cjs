// Deterministic control tests with fake DOM and GPU. Use tests/render.py for actual GLES.
const fs=require('fs'),assert=require('assert'),vm=require('vm');
async function test(name){
  const html=fs.readFileSync('dist/'+name+'.html','utf8');
  const assets=JSON.parse(html.split('Object.assign(assets,')[1].split(');\n')[0]);
  assets.title=name;assets.views=[{label:'A'}];
  assets.draws=assets.catalog.map(()=>[0,3,0,3,0,1,null,0]);
  const noop=()=>{},els={},attrs={};
  const make=()=>({hidden:false,style:{setProperty:noop},classList:{toggle:noop,contains:()=>false},children:[],
    add(x){this.children.push(x)},append(...x){this.children.push(...x);for(const c of x)if(c.id)els[c.id]=c},
    replaceChildren(){this.children=[]},setAttribute(k,v){this[k]=v},setPointerCapture:noop,animate:noop,blur:noop,addEventListener:noop});
  for(const [,id] of html.matchAll(/ id="([^"]+)"/g))els[id]=make();
  const el=id=>{assert(els[id],id);return els[id]};
  el('vision').hidden=true;
  const gl=new Proxy({getError:()=>0,NO_ERROR:0,checkFramebufferStatus:()=>1,FRAMEBUFFER_COMPLETE:1,
    uniform1i(k,v){attrs[k]=v}}, {get:(t,k)=>t[k]??noop});
  const context={assets,document:{body:make(),createElement:make},Option:class{},innerWidth:390,innerHeight:800,
    el,clamp:(x,a,b)=>Math.max(a,Math.min(b,x)),binary:noop,setTimeout};
  vm.runInNewContext(fs.readFileSync('core/visor.js','utf8'),vm.createContext(context));
  const visor=context.createVisor({canvas:make(),gl,invalidate:noop,ready:()=>true,stop:noop,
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
  for(const key of ['probes','lights']){
    click(key+'Tab');click('add');visor.draw();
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
