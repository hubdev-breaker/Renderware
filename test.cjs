const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const html=fs.readFileSync('out/Casa.html','utf8');
const js=html.split('<script>')[1].split('</script>')[0];
new vm.Script(js);
const a=JSON.parse(js.split('const assets=')[1].split(';\n')[0]);
for(const [key,f] of [['mesh','vertices.bin'],['index','elements.bin'],['map','light.png'],['field','field.png'],['direct','direct.png'],['indirect','indirect.png'],['studio','Materiais.html'],['radiance','radiance.png'],['sun','sun.png'],['sunSmall','sun-2k.png'],['compactSun','visibility.png'],['compactSmall','visibility-2k.png'],['mapSmall','light-2k.png'],['distance','distance.png'],['lut','view.png'],['localMap','local.png'],...a.tiles.map((s,i)=>[i,'t'+i+'.jpg'])]){
  assert(Buffer.from((typeof key==='number'?a.tiles[key]:a[key]).split(',').pop(),'base64').equals(fs.readFileSync('out/'+f)));
}
assert.equal(a.vs,fs.readFileSync('room.vert','utf8'));
assert.deepEqual(a.profiles,JSON.parse(fs.readFileSync('profiles.json','utf8')));
assert.deepEqual(Object.keys(a.fs),['light','medium','maximum']);
for(const name of Object.keys(a.profiles))assert.equal(a.fs[name],fs.readFileSync('out/'+name+'.frag','utf8'));
for(const name of Object.keys(a.profiles))assert.equal(a.compactFS[name],fs.readFileSync('out/'+name+'-compact.frag','utf8'));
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
p={x:1.56,y:13,z:1.43};move(p,0,3,0);assert(p.y>15.99);
move(p,0,-3,0);move(p,0,0,2);move(p,0,3,0);assert(p.y<=14.02);
p={x:0,y:15.9,z:1.43};move(p,0,3,0);assert(p.y<16.57);
let last=tourAt(0);
for(let i=1;i<=3240;i++){
 let q=tourAt(i/60);
 move(last,q.x-last.x,q.y-last.y,0);
 assert(Math.hypot(q.x-last.x,q.y-last.y)<.001);
 last=q
}
for(let j=0;j<50000;j++){
  move(p,Math.sin(j*.013)*.062,Math.cos(j*.037)*.046,Math.sin(j*.003)*.02);
  assert(p.x>-2.43&&p.x<2.06&&p.y>-.49&&p.y<18.78);
  for(const [a,b,c,d] of walls)assert(Math.hypot(p.x-clamp(p.x,a,b),p.y-clamp(p.y,c,d))>.182);
}`,{assert});
console.log('Offline payload, doorway, height, 3240 tour positions and 50000 collision steps passed.');


// Check the browser event loop wiring independently of the EGL shader check.
// This is a DOM/WebGL stub, not a browser compatibility test.
async function smokeTest(){
  let frame,draws=0,eye,resize,viewport;const optics={};
  const noop=()=>{};
  let saved,fail=false,compiled=0,active,uploads=0;
  const textures=new Set();
  const gl=new Proxy({
    FRAMEBUFFER_COMPLETE:1,checkFramebufferStatus:()=>1,
    createProgram:()=>++compiled,useProgram:p=>active=p,
    texImage2D:()=>uploads++,
    getUniformLocation:(_,name)=>name, getParameter:()=>4096,
    getProgramParameter:()=>true,getShaderParameter:()=>true,
    createTexture:()=>{const tex={};textures.add(tex);return tex},
    deleteTexture:t=>assert(textures.delete(t)),
    getError:()=>fail?1285:0,NO_ERROR:0, uniform3f:(loc,...args)=>{if(loc==='eye')eye=args},
    viewport:(...args)=>viewport=args, uniform2f:(key,...args)=>optics[key]=args,drawElements:()=>draws++
  },{get:(t,k)=>t[k]??noop});
  const items={};
  const dom=id=>items[id]??={style:{setProperty:noop},setAttribute(k,v){this[k]=v},classList:{toggle:noop},getBoundingClientRect:()=>({left:0,top:0}),
    setPointerCapture:noop,getContext:()=>gl};
  const browser={localStorage:{getItem:()=>saved,setItem:(k,v)=>saved=v},matchMedia:()=>({matches:false}),console,atob,innerWidth:1080,innerHeight:720,devicePixelRatio:1,
    Image:class{set src(v){assert(v.startsWith('data:image'));this.onload()}},
    document:{getElementById:dom,body:dom('body')},getComputedStyle:()=>({display:'none'}),
    addEventListener:(k,f)=>{if(k==="resize")resize=f},requestAnimationFrame:f=>frame=f,performance:{now:()=>0},
    onkeydown:null,onkeyup:null,onblur:null,setTimeout:noop};
  dom('meter').hidden=true;
  vm.runInNewContext(js,browser);
  await new Promise(resolve=>setImmediate(resolve));
  assert(draws>0);const initialDraws=draws;
  assert.equal(saved,'medium');assert.equal(active,1);assert.equal(compiled,2);
  assert.equal(dom('medium')['aria-pressed'],'true');
  frame(0);assert.equal(draws,initialDraws,'no redraw at rest');
  browser.innerWidth=1920;browser.innerHeight=1080;browser.devicePixelRatio=2;resize();
  assert.deepEqual(viewport,[0,0,2271,1277]);
  const before=uploads;
  await browser.onkeydown({code:'Digit3'});frame(0);
  assert.equal(active,3);assert.equal(saved,'maximum');
  assert.equal(uploads,before,'Medium and Maximum must reuse the atlas');
  assert.deepEqual(viewport,[0,0,3840,2160]);
  const pose=eye;
  assert.equal(textures.size,7);
  fail=true;await dom('light').onclick();fail=false;
  assert.equal(textures.size,7);
  assert.equal(dom('maximum')['aria-pressed'],'true');assert.equal(active,3);
  assert.deepEqual(viewport,[0,0,3840,2160]);
  await dom('light').onclick();frame(0);
  assert.deepEqual(eye,pose);
  assert.equal(saved,'light');assert.equal(textures.size,7);
  assert.deepEqual(viewport,[0,0,1280,720]);assert.equal(active,4);
  await browser.onkeydown({code:'KeyL'});assert.equal(saved,'medium');
  await dom('maximum').onclick();frame(0);
  assert.equal(compiled,4);
  assert.deepEqual(viewport,[0,0,3840,2160]);assert.deepEqual(eye,pose);
  browser.innerWidth=1080;browser.innerHeight=720;browser.devicePixelRatio=1;resize();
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
    dom('slider').value='31';dom('slider').oninput();
    for(let i=0;i<6;i++){
      const name=['light','medium','maximum'][i%3];
      const a1=dom(name).onclick(),a2=dom(name).onclick();
      await Promise.all([a1,a2]);frame(0);
      assert.equal(dom('slider').value,'31');assert.equal(textures.size,7);
      assert.deepEqual(eye,a.poses[Object.keys(a.refs).at(-1)].slice(0,3));
      assert.equal(saved,name);assert.equal(compiled,4);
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
  const moving=eye[1];await dom('light').onclick();frame(250);
  assert(eye[1]>moving);assert.equal(textures.size,7);
  browser.onkeydown({code:'KeyP'});
  for(let i=0;i<72;i++)frame(300+i*16);
  assert(dom('meter').textContent.includes('fps'));
  dom('tour').onclick();frame(1500);
  const rate=dom('meter').textContent;
  assert(rate.includes('fps')&&!rate.endsWith('· 0.0 fps'));
  frame(1600);assert.equal(dom('meter').textContent,rate);
  frame(2600);assert(dom('meter').textContent.endsWith('· 0.0 fps'));
  assert(!dom('meter').hidden);
  dom('objectsView').onclick();frame(2660);assert.deepEqual(eye,a.poses.objects.slice(0,3));
  dom('visit').onclick();frame(2700);assert.deepEqual(eye,a.poses.bedroom.slice(0,3));
  browser.onkeydown({code:'KeyP'});assert(dom('meter').hidden);
  const beforeSparse=uploads,position=eye;
  await dom('compact').onclick();frame(2800);
  assert.equal(uploads,beforeSparse+1);assert.equal(dom('compact')['aria-pressed'],'true');
  assert.equal(textures.size,7);assert.deepEqual(eye,position);
  await dom('medium').onclick();await dom('maximum').onclick();
  assert.equal(compiled,7);assert.equal(textures.size,7);
  const sparse=active;
  fail=true;await dom('compact').onclick();fail=false;
  assert.equal(active,sparse);assert.equal(textures.size,7);assert.equal(dom('compact')['aria-pressed'],'true');
  await dom('compact').onclick();frame(2900);
  assert.equal(dom('compact')['aria-pressed'],'false');assert.equal(active,3);
  assert.deepEqual(eye,position);assert.equal(textures.size,7);
  const n=uploads;
  fail=true;await dom('adaptive').onclick();fail=false;
  assert.equal(active,3);assert.equal(textures.size,7);
  assert.equal(dom('adaptive')['aria-pressed'],'false');
  await browser.onkeydown({code:'KeyG'});frame(3000);
  assert.equal(uploads,n+2);assert.deepEqual(eye,position);
  assert.equal(dom('adaptive')['aria-pressed'],'true');
  for(const name of ['light','medium','maximum']){
    await dom(name).onclick();await dom('compact').onclick();frame(3100);
    assert.equal(dom('adaptive')['aria-pressed'],'true');
    assert.deepEqual(eye,position);assert.equal(textures.size,7);
    await dom('compact').onclick()
  }
  assert.equal(compiled,13);
  await dom('adaptive').onclick();frame(3200);
  assert.equal(active,3);assert.equal(textures.size,7);
  assert.equal(dom('adaptive')['aria-pressed'],'false');
  await dom('bake').onclick();assert.equal(dom('passes').hidden,false);
  await dom('indirect').onclick();assert.equal(dom('indirect')['aria-pressed'],'true');
  await dom('light').onclick();assert.equal(dom('indirect')['aria-pressed'],'true');
  fail=true;await dom('direct').onclick();fail=false;
  assert.equal(dom('indirect')['aria-pressed'],'true');
  await dom('direct').onclick();assert.equal(dom('direct')['aria-pressed'],'true');
  await dom('bake').onclick();assert.equal(dom('passes').hidden,true);
  assert.equal(dom('total')['aria-pressed'],'true');assert.equal(textures.size,7);
  console.log('All 12 shader combinations, single-texture switch and rollback passed.');
  console.log('Profile changes, failed uploads, idle drawing, persistence and tour continuity passed.');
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
