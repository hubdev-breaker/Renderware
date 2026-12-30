// Solve real occlusion data and exercise the revision protocol without a DOM.
const fs=require('fs'),assert=require('assert');
const {transportSolver}=require('../runtime/lighting/solver.mjs');
const {createTransport}=require('../runtime/lighting/transport.mjs');
for(const name of ['Casa','Aurea']){
  const html=fs.readFileSync('dist/'+name+'.html','utf8');
  const {occluders:cfg,lighting,catalog}=JSON.parse(html.split('const assets=')[1].split(';\n')[0]);
  const idx=name==='Casa'?0:1;
  const solver=transportSolver({...cfg,area:lighting.area,sun:lighting.sun});
  const offset=cfg.cell*12;
  const edits=[[idx,{matrix:[1,0,0,0,1,0,0,0,1],p:[offset,0,0],pivot:[0,0,0]}]];
  const q={p:name==='Casa'?[0,2,1.5]:[0,0,1.55],u:[.42,0,0],v:[0,.28,0],normal:[0,0,-1],gain:1,radiance:[14,9,5]};
  const result=solver({edits,lights:[{q,sign:1}]});
  const {patch,lo,size,rgb,shape}=result;
  let opened=0,closed=0;
  for(let i=0;i<patch.length;i+=2){if(patch[i]<patch[i+1])opened++;if(patch[i]>patch[i+1])closed++}
  assert(opened&&closed&&rgb.some(x=>x>0));
  assert(patch.length<cfg.dim.reduce((n,x)=>n*x,2));
  const equal=solver({edits:[],lights:[{q,sign:1},{q,sign:-1}]});
  assert(!equal.patch&&equal.rgb.every(x=>x===0));
  const repeat=solver({edits,lights:[]});
  assert(repeat.rgb.some(x=>x!==0));assert.deepEqual(repeat.patch,patch);
  const single=solver({edits:[],lights:[{q,sign:1}]});
  const N=4*single.shape[0]*single.shape[1];
  assert(single.rgb.subarray(0,N).some(x=>x>0),'no direct response');
  assert(single.rgb.subarray(N,N*2).some(x=>x>0),'no bounce');
  assert(single.rgb.every(x=>x>=0),'negative response to added energy');
  const light=solver({edits:[],lights:[{q:{...q,radiance:[1,0,0]},sign:1}]});
  assert(light.rgb.every((v,j)=>j%4===0||v===0),'colour cross-talk');
  const beyond=solver({edits:[[idx,{...edits[0][1],p:[90,90,90]}]],lights:[]});
  assert.equal(beyond.clipped,true,'out-of-volume occlusion was silently lost');
  const off=solver({edits:[],lights:[{q,sign:-1}]});
  for(let j=0;j<single.rgb.length;j++)assert(Math.abs(single.rgb[j]+off.rgb[j])<1e-6);
  const removed=solver({edits:[[idx,{hidden:true}]],lights:[]});
  assert(removed.patch&&removed.rgb.some(x=>x!==0));
  assert.deepEqual(solver({edits:[],lights:[{q,sign:1}]}).rgb,single.rgb,'history leaked into current light');
  console.log(name,catalog[idx].label,{lo,size,opened,closed,volumeFraction:patch.length/cfg.dim.reduce((n,x)=>n*x,2)});
  if(process.argv[2])fs.writeFileSync(process.argv[2]+'/'+name+'.json',JSON.stringify({
    linear:true,lo,size,shape,offset,idx,q,patch:Buffer.from(patch).toString('base64'),rgb:Buffer.from(rgb.buffer).toString('base64')
  }));
}
let worker,notified=0;
class TestWorker{
  constructor(){worker=this;this.sent=[]}
  postMessage(msg){this.sent.push(msg)}
};

const tx=createTransport({clear(){},publish(){assert.fail()}}, {},()=>notified++,()=>new TestWorker());
tx.schedule([1],[]);tx.schedule([2],[]);tx.schedule([3],[]);
assert(tx.pending());assert.equal(worker.sent.length,2);
worker.onmessage({data:{id:1}});assert.equal(worker.sent[2].id,3);assert(!notified);
tx.schedule([],[]);worker.onmessage({data:{id:3,patch:1}});
assert(!tx.pending());assert.deepEqual(tx.status(),{failed:false,pending:false,patch:null,bounce:false});
console.log('PASS: latest revision wins, reset drops pending field');
