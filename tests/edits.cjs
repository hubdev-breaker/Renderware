// Produce the exact job inputs for both the runtime and the offscreen test.
const fs=require('fs'),path=require('path'),assert=require('assert');
const cases=require('./edits.json'),dir=process.argv[2],core=process.argv[3];
const factory=core&&fs.existsSync(path.join(core,'solver.mjs'))?require(path.resolve(core,'solver.mjs')).transportSolver:core?Function(fs.readFileSync(path.join(core,'hybrid.js'),'utf8')+';return transportSolver')():require('../runtime/lighting/solver.mjs').transportSolver;
// The resource store canonicalises JSON keys. Canonicalise both job envelopes
// before byte comparison, preserving array order and the exact binary payloads.
function jobJSON(data){
  return JSON.stringify(data,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)
    ?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v)
}
for(const [name,c] of Object.entries(cases)){
  const stem=path.join(dir,name);
  const a=JSON.parse(fs.readFileSync(stem+'.json','utf8'));
  const {occluders,lighting}=a;
  const solve=factory({...occluders,area:lighting.area,sun:lighting.sun});
  if(process.env.WARM){
    const start=performance.now();
    solve({edits:[],lights:[]});
    console.log(name,'prepare',Math.round(performance.now()-start),'ms')
  }
  const i=a.catalog.findIndex(q=>q.label===c.object),pivot=a.draws[i].slice(2,5);
  const add=(v,s)=>v.map((n,k)=>n+s[k]);
  const lamps=lighting.area.map((q,source)=>({...q,source,gain:1}));
  const probes=lighting.probes.map((q,source)=>({...q,source,radius:q.radius??Math.max(1,.68*Math.hypot(...q.hi.map((x,k)=>x-q.lo[k])))}));
  for(const test of ['off','color','light','move','remove']){
    const base=lamps[c.emitter],q=structuredClone(base),scene=structuredClone(lamps);
    const object=['move','remove'].includes(test),remove=test==='remove';
    if(test==='off')q.gain=0;
    if(test==='color')q.radiance=q.radiance.map((x,k)=>x*c.tint[k]);
    if(test==='light')q.p=add(q.p,c.lightStep);
    scene[c.emitter]=q;
    const lights=object?[]:[{q:base,sign:-1},{q,sign:1}];
    const offset=remove?[0,0,0]:c.objectStep,p=add(pivot,offset);
    const edits=object?[[i,{pivot,p,hidden:remove,matrix:[1,0,0,0,1,0,0,0,1]}]]:[];
    if(process.env.LEGACY&&remove)edits[0][1].p=[1e4,1e4,1e4];
    const start=performance.now();
    const data=solve({edits,lights});
    console.log(name,test,Math.round(performance.now()-start),'ms',data.size,data.shape);
    for(const k of ['rgb','patch'])if(data[k])data[k]=Buffer.from(data[k].buffer,data[k].byteOffset,data[k].byteLength).toString('base64');
    const f=stem+'-'+test;
    fs.writeFileSync(f+'.job',jobJSON({...data,idx:object?i:-1,offset,remove,lights}));
    const objects=object?[{name:c.object,pivot,p,scale:[1,1,1],rotation:[0,0,0],...(remove?{hidden:true}:{})}]:[];
    fs.writeFileSync(f+'.json',JSON.stringify({version:2,scene:a.title,lights:scene,probes,objects}));
  }
}
