const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const html=fs.readFileSync('out/Casa.html','utf8');
const js=html.split('<script>')[1].split('</script>')[0];
new vm.Script(js);
const a=JSON.parse(js.split('const assets=')[1].split(';\n')[0]);
for(const [key,f] of [['mesh','mesh'],['index','index'],['map','light.png'],['field','field.png'],['shadow','shadow.png'],['distance','distance.png'],['lut','view.png'],...a.tiles.map((s,i)=>[i,'t'+i+'.jpg'])]){
  assert(Buffer.from((typeof key==='number'?a.tiles[key]:a[key]).split(',').pop(),'base64').equals(fs.readFileSync('out/'+f)));
}
for(const [key,path] of [['vs','room.vert'],['fs','out/compiled.frag']])assert.equal(a[key],fs.readFileSync(path,'utf8'));
for(const [k,data] of Object.entries(a.refs)){
  assert(Buffer.from(data.split(',')[1],'base64').equals(fs.readFileSync('out/'+k+'-cycles.png')))
}
assert.deepEqual(a.poses,JSON.parse(fs.readFileSync('views.json','utf8')));
assert(!html.match(/(?:src|href)="https?:/));
vm.runInNewContext(fs.readFileSync('motion.js','utf8')+`
let p=start();
move(p,0,13,0);assert(p.y>13);
move(p,0,-13,0);assert(Math.abs(p.y-start().y)<.001);
move(p,-12,0,0);assert(p.x>-.97);
move(p,0,4,0);assert(p.y<1.8);
p=start();move(p,0,0,3);move(p,0,9,0);assert(p.y<=7.16);
let last=tourAt(0);
for(let i=1;i<=2400;i++){
 let q=tourAt(i/60);
 move(last,q.x-last.x,q.y-last.y,0);
 assert(Math.hypot(q.x-last.x,q.y-last.y)<.001);
 last=q
}
for(let j=0;j<50000;j++){
  move(p,Math.sin(j*.013)*.062,Math.cos(j*.037)*.046,Math.sin(j*.003)*.02);
  assert(p.x>-2.43&&p.x<2.06&&p.y>-.49&&p.y<14.04);
  for(const [a,b,c,d] of walls)assert(Math.hypot(p.x-clamp(p.x,a,b),p.y-clamp(p.y,c,d))>.182);
}`,{assert});
console.log('Offline payload, doorway, height, 2400 tour positions and 50000 collision steps passed.');


// Check the browser event loop wiring independently of the EGL shader check.
// This is a DOM/WebGL stub, not a browser compatibility test.
async function smokeTest(){
  let frame,draws=0,eye,resize,viewport;const optics={};
  const noop=()=>{};
  const gl=new Proxy({
    getUniformLocation:(_,name)=>name, getParameter:()=>4096,
    getProgramParameter:()=>true,getShaderParameter:()=>true,
    getError:()=>0,NO_ERROR:0, uniform3f:(loc,...args)=>{if(loc==='eye')eye=args},
    viewport:(...args)=>viewport=args, uniform2f:(key,...args)=>optics[key]=args,drawElements:()=>draws++
  },{get:(t,k)=>t[k]??noop});
  const items={};
  const dom=id=>items[id]??={style:{},setAttribute:noop,classList:{toggle:noop},getBoundingClientRect:()=>({left:0,top:0}),
    setPointerCapture:noop,getContext:()=>gl};
  const browser={console,atob,innerWidth:1080,innerHeight:720,devicePixelRatio:1,
    Image:class{set src(v){assert(v.startsWith('data:image'));this.onload()}},
    document:{getElementById:dom,body:dom('body')},getComputedStyle:()=>({display:'none'}),
    addEventListener:(k,f)=>{if(k==="resize")resize=f},requestAnimationFrame:f=>frame=f,performance:{now:()=>0},
    onkeydown:null,onkeyup:null,onblur:null,setTimeout:noop};
  vm.runInNewContext(js,browser);
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(draws,1);
  dom('bake').onclick();dom('bake').onclick();
  if(Object.keys(a.refs).length){
    dom('compare').onclick();
    for(const k of Object.keys(a.refs)){
      dom(k).onclick();frame(0);
      assert.deepEqual(eye,a.poses[k].slice(0,3));
      assert.equal(dom('reference').src,a.refs[k]);
      const [f,cx,cy]=a.poses[k].length===8?a.poses[k].slice(5):[916.48,768,512];
      assert(Math.abs(optics.scale[0]-f/768)<1e-6&&Math.abs(optics.scale[1]-f/512)<1e-6);
      assert(Math.abs(optics.shift[0]-(cx/768-1))<1e-6&&Math.abs(optics.shift[1]-(1-cy/512))<1e-6)
    }
    browser.innerWidth=390;browser.innerHeight=844;resize();
    assert.deepEqual(viewport,[0,292,390,260]);
    dom('exit').onclick();assert.deepEqual(viewport,[0,0,390,844]);
    dom('reset').onclick();frame(0)
  }
  const y=eye[1];
  browser.onkeydown({code:'KeyW'});frame(50);browser.onkeyup({code:'KeyW'});
  assert(eye[1]>y);
  dom('pad').onpointerdown({pointerId:1,clientX:57,clientY:4});
  dom('scene').onpointerdown({pointerId:2,clientX:12,clientY:13});
  dom('scene').onpointermove({pointerId:2,clientX:130,clientY:55});
  frame(100);assert(eye[1]>y+.1&&eye[0]>0);
  dom('pad').onlostpointercapture();dom('scene').onlostpointercapture();
  dom('reset').onclick();frame(150);assert.equal(eye[1],y);
  dom('tour').onclick();frame(200);assert(eye[1]>y);
  console.log('Keyboard, multitouch, reset and tour event wiring passed in stub DOM.');
}
smokeTest().catch(e=>{console.error(e);process.exitCode=1});
// Check the offline folder against the single-file edition including all binary fields.
const folder='out/player/';
const page=fs.readFileSync(folder+'index.html','utf8');
const assembled={};
for(const match of page.matchAll(/<script src="([^"]+)"><\/script>/g)){
  vm.runInNewContext(fs.readFileSync(folder+match[1],'utf8'),assembled)
}
const line=page.split('const assets=')[1].split(';\n')[0];
assert.equal(JSON.stringify(Object.entries(vm.runInNewContext(line,assembled)).sort()),JSON.stringify(Object.entries(a).sort()));
console.log('Portable and folder editions match');
