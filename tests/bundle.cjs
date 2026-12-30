// Execute both shipped bundles with simulated DOM, animation ticks and GL.
// The actual mesh, index and image payloads are read from the script chunks.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
async function run(name,launch=false,fault="",root="dist",sample=false){
 const html=fs.readFileSync((process.env.VIEWER||process.env.PORTABLE||root)+'/'+name+'.html','utf8'),els={},noop=()=>{};
 const files=[],listeners={};
 let failures=0,images=0,peak=0,total=html.length;
 let workers=0,hybrid=0,correction=0,frames=[],pick=0,draws=0,transformed=0,method=0;
 const gl=new Proxy({getError:()=>0,NO_ERROR:0,checkFramebufferStatus:()=>1,FRAMEBUFFER_COMPLETE:1,
   shaderSource:(_,source)=>{if(source.includes('#define RW_HYBRID'))hybrid++},
   createTexture:()=>({}),createProgram:()=>({}),getParameter:()=>fault==="unsupported"?128:8192,getShaderParameter:()=>true,
   getProgramParameter:()=>true,getUniformLocation:(_,key)=>key,createVertexArray:()=>({}),
   uniform1i:(k,v)=>{if(k==='scan')method=v;if(k==='hasBounce')correction=v;if(k==='transformed'&&v)transformed++},
   drawElements:()=>draws++,readPixels:(x,y,w,h,t,f,id)=>{pick++;assert(x===0&&y===0&&w===1&&h===1);id.set(method===8?[0,128,3,255]:[1,0,name==='Casa'?3:2,255])}},
 {get:(t,k)=>t[k]??(k.toUpperCase&&k.toUpperCase()===k?1:noop)});
 // A/B replay records the effective camera, shader inputs and indexed draws,
 // including the reflection pass. The separate timed loop omits recording.
 let recording=false;
 const trace=require('node:crypto').createHash('sha256');
 if(sample){
   let bindings=new Map(),state=null;
   gl.useProgram=program=>{
     if(!bindings.has(program))bindings.set(program,{});
     state=bindings.get(program)
   };
   for(const fn of ['uniform1i','uniform2i','uniform1f','uniform2f','uniform3f','uniform4f','uniform2fv','uniform3fv','uniformMatrix3fv']){
     const original=gl[fn];
     gl[fn]=(key,...args)=>{
       if(recording)state[key]=args.length===1?args[0]:args;
       original(key,...args)
     }
   }
   gl.drawElements=(...args)=>{
     draws++;
     if(recording)trace.update(JSON.stringify([args,Object.keys(state).sort().map(k=>[k,state[k]])]))
   };
   recording=true
 }
 const make=()=>({hidden:false,lastChild:{},style:{setProperty:noop},classList:{remove:noop,toggle:noop,contains:()=>false},children:[],
  add(x){this.children.push(x)},append(...x){this.children.push(...x);for(const c of x)if(c.id)els[c.id]=c},
  replaceChildren(){this.children=[]},setAttribute(k,v){this[k]=v},setPointerCapture:noop,animate:noop,blur:noop,addEventListener:noop,
  before(x){els[x.id]=x},getContext:()=>gl,remove:noop,removeAttribute:noop,open:false});
 for(const [,id] of html.matchAll(/ id="([^"]+)"/g))els[id]=make();
 for(const [,id,body] of html.matchAll(/<script type="application\/octet-stream" id="([^"]+)">([^<]+)<\/script>/g))els[id].textContent=body;
 const el=id=>{assert(els[id],id);return els[id]};
 if(!process.env.VIEWER){el('vision').hidden=true;el('scanOpen').disabled=true}
 else assert(!els.vision&&!els.scanOpen&&!html.includes('tools/inspector/'));
 el('meter').hidden=true;
 el('recovery').hidden=true;
 el('scene').addEventListener=(k,f)=>{listeners[k]=f};
 const context={document:{body:make(),createElement:make,getElementById:el},console,Option:class{},clearTimeout,innerWidth:390,innerHeight:800,
    Image:class{set src(url){
      assert(/^data:image/.test(url));
      peak=Math.max(peak,++images);
      queueMicrotask(()=>{images--;if(fault==='image')this.onerror();else this.onload()})
    }removeAttribute(){}},atob,devicePixelRatio:1.5,requestAnimationFrame:f=>frames.push(f),onkeydown:null,onkeyup:null,onblur:null,
    addEventListener:noop,URLSearchParams,location:{hash:'#menu',search:launch?'?gi=hybrid':''},performance:{now:()=>0},setTimeout:noop,getComputedStyle:()=>({display:'none'})};
 // Execute the exact serialized worker source in its own global context.
 Object.assign(context,{
   Blob:class{constructor(parts){this.source=parts.join('')}},
   URL:{createObjectURL:b=>b.source,revokeObjectURL:noop},
   Worker:class{
     constructor(source){
       workers++;
       this.scope={atob,postMessage:data=>this.onmessage({data})};
       vm.runInNewContext(source,{self:this.scope,atob})
     }
     postMessage(data){this.scope.onmessage({data})}
   }
 });
 context.document.head={append(node){
   const path=node.src.split('?')[0];
   files.push(path);
   const fail=files.length===1;
   if(fault==='missing'||(fault==='retry'&&fail)){failures++;node.onerror();return}
   const code=fs.readFileSync(root+'/'+path,'utf8');total+=code.length;
   context.document.currentScript=node;
   vm.runInContext(code,context);context.document.currentScript=null;
   if(fault==='corrupt'&&fail){node.payload='!'+node.payload.slice(1);failures++}
   node.onload()
 }};
 if(fault)context.console={error:noop,log:noop};
 if(fault==='light')context.location.search='?quality=light';
 if(fault==='memory'){
   let first=true;
   gl.getError=()=>{if(first){first=false;return 1285}return 0}
 }
 vm.createContext(context);
 for(const [,href,source] of html.matchAll(/<script(?: src="([^"]+)")?>([\s\S]*?)<\/script>/g)){
   const r=vm.runInContext(href?fs.readFileSync(root+'/'+href,'utf8'):source,context);
   if(r?.then)await r;
 }
 if(['unsupported','missing','memory','image'].includes(fault)){
   assert(!el('recovery').hidden&&el('scanOpen').disabled);
   assert(el('status').textContent&&el('retry').onclick&&el('lightBoot').onclick);
   if(fault==='missing')assert.equal(failures,2);
   console.log(name,fault,'recovery PASS',el('status').textContent);return
 }
 if(process.env.VARIANT){
   assert(el('recovery').hidden&&draws>0,el('status').textContent);
   assert.equal(el('worldState')['data-gi'],'active');
   assert(hybrid&&correction&&transformed);
   assert.equal(workers,0);
   el('worldPre').onclick();frames.shift()(100);
   assert.equal(el('worldState')['data-gi'],'off');
   el('worldNew').onclick();frames.shift()(200);
   assert.equal(el('worldState')['data-gi'],'active');assert.equal(workers,0);
   console.log(name,'prepared variant PASS, no worker on launch or toggle');
   return
 }
 if(process.env.VIEWER){
   assert(el('recovery').hidden&&draws>0,el('status').textContent);
   assert.equal(el('worldState')['data-gi'],launch?'baked':'off');
   const before=draws;
   context.onkeydown({code:'KeyW',target:{matches:()=>false}});frames.shift()(100);
   context.onkeyup({code:'KeyW'});assert(draws>before);
   el(launch?'worldPre':'worldNew').onclick();frames.shift()(200);
   assert.equal(el('worldState')['data-gi'],launch?'off':'baked');
   await el('light').onclick();frames.shift()(300);assert.equal(el('light')['aria-pressed'],'true');
   console.log(name,'viewer only PASS',launch?'hybrid':'fixed');return
 }
 assert(!el('scanOpen').disabled,el('status').textContent);
 assert(el('recovery').hidden);
 const manifest=vm.runInContext('assets',context);
 assert.equal(peak,1);
 for(const item of [manifest.direct,manifest.indirect,manifest.radiance,...Object.values(manifest.refs),
           fault==='light'?manifest.map:manifest.mapSmall]){
   for(const [file] of item.parts||[])assert(!files.includes(manifest.folder+file),'eager load '+file);
 }
 console.log(name,fault||'initial',files.length,'files',total,'chars');
 if(process.env.PORTABLE)assert.equal(files.length,0);
 if(fault){
   if(fault==='retry'||fault==='corrupt')assert.equal(failures,1);
   if(fault==='light')assert.equal(el('light')['aria-pressed'],'true');
   listeners.webglcontextlost({preventDefault:noop});assert(!el('recovery').hidden);
   assert(el('status').textContent.includes('WebGL'));return
 }
 let now=0;const next=()=>frames.shift()(now+=110);
 if(sample){
   const canvas=el('scene');
   canvas.onpointerdown({pointerId:1,clientX:0,clientY:0});
   let steps=0;
   function step(){
     steps++;
     canvas.onpointermove({pointerId:1,clientX:42*Math.sin(steps*.05),clientY:18*Math.sin(steps*.03)});
     next()
   }
   const samples=[];
   for(let i=0;i<120;i++)step();
   const signature=trace.digest('hex'),recorded=draws;recording=false;
   for(let block=0;block<26;block++){
     const start=performance.now();
     for(let i=0;i<120;i++)step();
     if(block>=6)samples.push((performance.now()-start)/120)
   }
   samples.sort((a,b)=>a-b);
   return {signature,recorded,draws,ms:samples[10]}
 }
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
 await el('maximum').onclick();next();assert.equal(el('maximum')['aria-pressed'],'true');
 await el('light').onclick();next();assert.equal(el('light')['aria-pressed'],'true');
 await el('medium').onclick();next();assert.equal(el('medium')['aria-pressed'],'true');
 await el('direct').onclick();next();assert.equal(el('direct')['aria-pressed'],'true');
 await el('total').onclick();next();assert.equal(el('total')['aria-pressed'],'true');
 console.log(name,'full bundle PASS',pick,'reads',draws,'draws');
}
async function compareDispatch(root){
  for(const n of ['Casa','Aurea']){
    const rows=[];
    for(const dir of [root,'dist','dist',root])rows.push(await run(n,false,'',dir,true));
    const {signature,recorded,draws}=rows[0];
    assert(rows.every(r=>r.signature===signature&&r.recorded===recorded&&r.draws===draws),JSON.stringify(rows));
    console.log('Replay',n,JSON.stringify({signature,recorded,draws,medianBlocksMs:rows.map(r=>r.ms)}))
  }
}
(async()=>{
  if(process.env.BASELINE)return compareDispatch(process.env.BASELINE);
  for(const n of ['Casa','Aurea']){
    if(process.env.VARIANT)await run(n+'-move',false,'',process.env.VARIANT);
    else if(process.argv.includes('--faults')){
      for(const f of ['missing','unsupported','memory','image','retry','corrupt','light'])await run(n,false,f)
    }else{
      await run(n);await run(n,true)
    }
  }
})().catch(e=>{console.error(e);process.exit(1)})
