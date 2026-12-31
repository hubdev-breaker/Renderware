// node --expose-gc tests/transport_memory.cjs Casa [path/to/runtime/lighting]
// Each invocation runs one isolated solver. The report separates collected
// retained data from the heap immediately after a solve. Neither is peak RSS.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {transportSolver}=require(path.resolve(process.argv[3]||'runtime/lighting','solver.mjs'));
const name=process.argv[2],test=require('./edits.json')[name];
const {lighting,catalog,draws,occluders}=JSON.parse(fs.readFileSync('dist/'+name+'.html','utf8').split('const assets=')[1].split(';\n')[0]);
const id=catalog.findIndex(o=>o.label===test.object);
assert(id>=0&&global.gc);
const pivot=draws[id].slice(2,5),q={...lighting.area[test.emitter],source:test.emitter,gain:1};
const matrix=[1,0,0,0,1,0,0,0,1],p=pivot.map((v,i)=>v+test.objectStep[i]);
const move=[[id,{pivot,p,matrix}]],remove=[[id,{pivot,p:pivot,matrix,hidden:true}]];
const edits=[['off',[],[{q,sign:-1}]],['move',move,[]],['remove',remove,[]],['repeat',move,[]],['light+move',move,[{q,sign:-1}]],['reset',[],[]]];
function memory(gc=false){
  if(gc)global.gc();
  const {heapUsed,arrayBuffers,rss}=process.memoryUsage();
  return {heapUsed,arrayBuffers,rss}
}
const start=memory(true),solve=transportSolver({...occluders,area:lighting.area,sun:lighting.sun});
const results={};
for(const [label,objects,lights] of edits){
  const t=performance.now();
  let r=solve({edits:objects,lights});
  const ms=performance.now()-t,live=memory();
  const h=createHash('sha256');
  for(const a of [r.rgb,r.patch])if(a)h.update(a);
  h.update(JSON.stringify([r.lo,r.size,r.shape,r.clipped]));
  const hash=h.digest('hex');
  if(label==='repeat')assert.equal(hash,results.move.hash);
  if(label==='reset')assert(!r.patch&&!r.rgb);
  r=null;
  results[label]={ms,hash,live,retained:memory(true)}
}
console.log(JSON.stringify({name,start,results}));
