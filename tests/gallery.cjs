// Execute player events with a stub DOM and a GL command recorder. Pixel tests use EGL separately.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const root=path.resolve(process.argv[2]||path.join(__dirname,'..'));
const menu=fs.readFileSync(path.join(root,'index.html'),'utf8');
const entries=Array.from(menu.matchAll(/<a class="scene" href="([^"]+)"/g),m=>m[1]);
assert.equal(entries.length,2);assert.equal(new Set(entries).size,2);
for(const [,p] of menu.matchAll(/(?:src|href)="([^"]+)"/g))assert(fs.existsSync(path.join(root,p.split('#')[0])),p);
async function test(href,width,height){
 const [file,fragment]=href.split('#'),html=fs.readFileSync(path.join(root,file),'utf8');
 const elements={},calls=[],errors=[],events={};
 let nextFrame,back;
 const command=new Proxy({
    getParameter:()=>8192,getShaderParameter:()=>true,getProgramParameter:()=>true,
    getUniformLocation:(p,k)=>k,checkFramebufferStatus:()=>1,FRAMEBUFFER_COMPLETE:1,
    NO_ERROR:0,getError:()=>0,TEXTURE0:33984,TEXTURE7:33991,drawElements:(...args)=>calls.push('draw'),
    uniform1i:(k,v)=>{if(k==='reflectionPass')calls.push(v)}
 },{get(t,k){if(k in t)return t[k];if(k.toUpperCase()===k)return 1;return ()=>({})}});
 function element(){return {hidden:true,style:{setProperty(){}},classList:{toggle(){}},getContext:()=>command,
  add(){},before(e){elements[e.id]=e},setAttribute(){},blur(){},removeAttribute(){},showModal(){},close(){}}}
 for(const [,id] of html.matchAll(/ id="([^"]+)"/g))elements[id]=element();
 const ctx=vm.createContext({
   document:{getElementById:id=>elements[id],body:element(),createElement:element,fullscreenEnabled:false},
   location:{hash:'#'+fragment,assign:p=>back=p},console:{error:e=>errors.push(e)},TextDecoder,
   Image:class{set src(v){assert(v.startsWith('data:image/'));this.onload()}},Option:class{},
   requestAnimationFrame:f=>nextFrame=f,setTimeout(){},addEventListener:(k,f)=>events[k]=f,
   innerWidth:width,innerHeight:height,devicePixelRatio:2,performance:{now:()=>0},getComputedStyle:()=>({display:'none'}),
   localStorage:{getItem(){throw Error('disabled')},setItem(){throw Error('disabled')}},
   atob:()=>'',onkeydown:null,onkeyup:null,onblur:null
 });
 for(const [,src,source] of html.matchAll(/<script(?: src="([^"]+)")?>([\s\S]*?)<\/script>/g)){
   const code=src?fs.readFileSync(path.resolve(root,path.dirname(file),src),'utf8'):source;
   await vm.runInContext(code,ctx,{filename:src||file});
 }
 if(errors.length)throw errors[0];
 const assets=vm.runInContext('assets',ctx);
 assert(calls.includes('draw'));assert.equal(elements.status.hidden,true);
 assert.equal(elements.menu.hidden,false);elements.menu.onclick();
 assert.equal(path.resolve(root,path.dirname(file),back),path.join(root,'index.html'));
 for(let i=0;i<assets.views.length;i++){
   elements.views.value=String(i);elements.views.onchange({target:elements.views});nextFrame(100+i)
 }
 for(const mode of ['light','medium','maximum']){
   calls.length=0;await elements[mode].onclick();events.resize();nextFrame(300);
   assert(calls.includes('draw'));assert.equal(calls.includes(1),mode!=='light'&&assets.render.reflectionPlane!==undefined)
 }
 await elements.bake.onclick();calls.length=0;nextFrame(400);assert(!calls.includes(1));
 await elements.direct.onclick();await elements.indirect.onclick();await elements.bake.onclick();
 await elements.adaptive.onclick();await elements.compact.onclick();
 elements.tour.onclick();nextFrame(500);elements.reset.onclick();elements.compare.onclick();nextFrame(600);elements.exit.onclick();
 assert.deepEqual(errors,[]);
 console.log('PASS',file,width,height,assets.views.length,'views, return, quality, bake, tour and comparison')
}
(async()=>{for(const p of entries)for(const [w,h] of [[390,844],[1536,900]])await test(p,w,h)})().catch(e=>{console.error(e);process.exitCode=1})
