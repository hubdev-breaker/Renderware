// Solve real occlusion data and exercise the revision protocol without a DOM.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const context=vm.createContext({atob,console});
vm.runInContext(fs.readFileSync('core/hybrid.js','utf8'),context);
for(const name of ['Casa','Aurea']){
  const html=fs.readFileSync('dist/'+name+'.html','utf8');
  const {occluders:cfg,lighting,catalog}=JSON.parse(html.split('Object.assign(assets,')[1].split(');\n')[0]);
  const idx=name==='Casa'?0:1;
  const solver=context.transportSolver(cfg);
  const offset=cfg.cell*12;
  const edits=[[idx,{matrix:[1,0,0,0,1,0,0,0,1],p:[offset,0,0],pivot:[0,0,0]}]];
  const q={p:name==='Casa'?[0,2,1.5]:[0,0,1.55],u:[.42,0,0],v:[0,.28,0],normal:[0,0,-1],gain:1,radiance:[14,9,5]};
  const result=solver({edits,lights:[{q,sign:1}]});
  const {patch,lo,size,rgb,shape}=result;
  let opened=0,closed=0;
  for(let i=0;i<patch.length;i+=2){if(patch[i]<patch[i+1])opened++;if(patch[i]>patch[i+1])closed++}
  assert(opened&&closed&&rgb.some(x=>x>128));
  assert(patch.length<cfg.dim.reduce((n,x)=>n*x,2));
  const equal=solver({edits:[],lights:[{q,sign:1},{q,sign:-1}]});
  assert(!equal.patch&&equal.rgb.every(x=>x===128));
  const repeat=solver({edits,lights:[]});
  assert(!repeat.rgb);assert.deepEqual(repeat.patch,patch);
  console.log(name,catalog[idx].label,{lo,size,opened,closed,volumeFraction:patch.length/cfg.dim.reduce((n,x)=>n*x,2)});
  if(process.argv[2])fs.writeFileSync(process.argv[2]+'/'+name+'.json',JSON.stringify({
    lo,size,shape,offset,idx,q,patch:Buffer.from(patch).toString('base64'),rgb:Buffer.from(rgb).toString('base64')
  }));
}
let worker,notified=0;
context.Worker=class{
  constructor(){worker=this;this.sent=[]}
  postMessage(msg){this.sent.push(msg)}
};
Object.assign(context,{URL:{createObjectURL:()=>'',revokeObjectURL:()=>{}},Blob:class{}});
const tx=context.createTransport({}, {},()=>notified++);
tx.schedule([1],[]);tx.schedule([2],[]);tx.schedule([3],[]);
assert(tx.pending());assert.equal(worker.sent.length,2);
worker.onmessage({data:{id:1}});assert.equal(worker.sent[2].id,3);assert(!notified);
tx.schedule([],[]);worker.onmessage({data:{id:3,patch:1}});
assert(!tx.pending());assert(!tx.status());
console.log('PASS: latest revision wins, reset drops pending field');
