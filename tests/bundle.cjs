// Execute both shipped bundles with simulated DOM, animation ticks and GL.
// The actual mesh, index and image payloads are read from the script chunks.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
async function run(name,launch=false){
 const html=fs.readFileSync('dist/'+name+'.html','utf8'),els={},noop=()=>{};
 let hybrid=0,correction=0,frames=[],pick=0,draws=0,transformed=0,method=0;
 const gl=new Proxy({getError:()=>0,NO_ERROR:0,checkFramebufferStatus:()=>1,FRAMEBUFFER_COMPLETE:1,
   shaderSource:(_,source)=>{if(source.includes('#define RW_HYBRID'))hybrid++},
   createTexture:()=>({}),createProgram:()=>({}),getParameter:()=>8192,getShaderParameter:()=>true,
   getProgramParameter:()=>true,getUniformLocation:(_,key)=>key,createVertexArray:()=>({}),
   uniform1i:(k,v)=>{if(k==='scan')method=v;if(k==='hasBounce')correction=v;if(k==='transformed'&&v)transformed++},
   drawElements:()=>draws++,readPixels:(x,y,w,h,t,f,id)=>{pick++;assert(x===0&&y===0&&w===1&&h===1);id.set(method===8?[0,128,3,255]:[1,0,name==='Casa'?3:2,255])}},
 {get:(t,k)=>t[k]??(k.toUpperCase&&k.toUpperCase()===k?1:noop)});
 const make=()=>({hidden:false,lastChild:{},style:{setProperty:noop},classList:{remove:noop,toggle:noop,contains:()=>false},children:[],
  add(x){this.children.push(x)},append(...x){this.children.push(...x);for(const c of x)if(c.id)els[c.id]=c},
  replaceChildren(){this.children=[]},setAttribute(k,v){this[k]=v},setPointerCapture:noop,animate:noop,blur:noop,addEventListener:noop,
  before(x){els[x.id]=x},getContext:()=>gl,open:false});
 for(const [,id] of html.matchAll(/ id="([^"]+)"/g))els[id]=make();
 const el=id=>{assert(els[id],id);return els[id]};
 el('vision').hidden=true;el('scanOpen').disabled=true;el('meter').hidden=true;
 const context={document:{body:make(),createElement:make,getElementById:el},console,Option:class{},innerWidth:390,innerHeight:800,
    Image:class{set src(url){queueMicrotask(()=>this.onload())}},atob,devicePixelRatio:1.5,requestAnimationFrame:f=>frames.push(f),onkeydown:null,onkeyup:null,onblur:null,
    addEventListener:noop,URLSearchParams,location:{hash:'#menu',search:launch?'?gi=hybrid':''},performance:{now:()=>0},setTimeout:noop,getComputedStyle:()=>({display:'none'})};
 // Execute the exact serialized worker source in its own global context.
 Object.assign(context,{
   Blob:class{constructor(parts){this.source=parts.join('')}},
   URL:{createObjectURL:b=>b.source,revokeObjectURL:noop},
   Worker:class{
     constructor(source){
       this.scope={atob,postMessage:data=>this.onmessage({data})};
       vm.runInNewContext(source,{self:this.scope,atob})
     }
     postMessage(data){this.scope.onmessage({data})}
   }
 });
 vm.createContext(context);
 for(const [,href,source] of html.matchAll(/<script(?: src="([^"]+)")?>([\s\S]*?)<\/script>/g)){
   const r=vm.runInContext(href?fs.readFileSync('dist/'+href,'utf8'):source,context);
   if(r?.then)await r;
 }
 assert(!el('scanOpen').disabled,el('status').textContent);
 let now=0;const next=()=>frames.shift()(now+=110);
 const status=phase=>{
   for(const id of ['scanState','worldState'])assert.equal(el(id)['data-gi'],phase,id+' '+el(id).textContent);
   assert.equal(el('worldPre')['aria-pressed'],el('giPre')['aria-pressed']);
   assert.equal(el('worldNew')['aria-pressed'],el('giNew')['aria-pressed']);
 };
 next();
 if(launch){
   status('baked');assert(el('vision').hidden);assert.equal(hybrid,0);
   el('worldPre').onclick();next();status('off');
   console.log(name,'direct hybrid launch PASS');return
 }
 status('off');el('worldNew').onclick();next();status('baked');
 context.onkeydown({code:'KeyB',target:{matches:()=>false}});next();status('off');
 await el('scanOpen').onclick();next();next();assert.equal(pick,0);assert(el('manipulate').hidden);
 const choose=i=>{el('vList').value=i;el('vList').onchange()};
 choose(0);next();assert(!el('manipulate').hidden);
 await el('ch7').onclick();next();assert.equal(method,7);
 await el('ch0').onclick();next();
 const idle=draws;next();next();assert.equal(draws,idle);assert.equal(pick,0);assert.equal(hybrid,0);
 el('axis0').value='2';el('axis0').onchange();next();assert(transformed>0);assert.equal(hybrid,0);status('off');
 await el('vExit').onclick();next();
 el('worldNew').onclick();next();status('active');assert(hybrid>0);assert(correction);
 await el('scanOpen').onclick();next();status('active');
 el('giPre').onclick();next();assert.equal(el('giPre')['aria-pressed'],'true');
 const baseline=transformed;el('giNew').onclick();next();
 assert.equal(el('giNew')['aria-pressed'],'true');assert(transformed>baseline);
 await el('probesTab').onclick();choose(1);for(let i=0;i<145;i++)next();
 assert(pick<3);assert(el('share').textContent.includes('50,0'),el('share').textContent);
 await el('lightsTab').onclick();choose(0);next();assert.equal(el('vList').value,0);
 await el('vExit').onclick();assert(el('vision').hidden);
 console.log(name,'full bundle PASS',pick,'reads',draws,'draws');
}
(async()=>{for(const n of ['Casa','Aurea']){await run(n);await run(n,true)}})().catch(e=>{console.error(e);process.exit(1)})
