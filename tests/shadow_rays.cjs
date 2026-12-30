// Record a stratified subset of the solver's actual front-facing receiver/emitter rays.
// Node tests/shadow_rays.cjs <jobs> <output> [solver.mjs]
const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
const cases=require('./edits.json'),[src,out,solver='runtime/lighting/solver.mjs']=process.argv.slice(2);
fs.mkdirSync(out,{recursive:true});
const text=fs.readFileSync(solver,'utf8').replace('export function','function');
const tapped=text.replace(/if\((d>[0-9.]+&&trace\(grid,[^;]+?d-[0-9.]+,true\)>=0)\)continue;/,
  'if(record(x,y,z,a,b,c,t,$1))continue;');
assert.notEqual(text,tapped);
for(const [name,c] of Object.entries(cases)){
  const {lighting,occluders}=JSON.parse(fs.readFileSync(path.join(src,name+'.json'),'utf8'));
  const {cell,origin}=occluders,cfg={...occluders,area:lighting.area,sun:lighting.sun};
  let rows=[],index=0;
  function record(x,y,z,a,b,c,t,blocked){
    if(index++%13===0)rows.push(x,y,z,a,b,c,...t,Number(blocked));
    return blocked
  }
  const solve=Function('record',tapped+';return transportSolver')(record)(cfg);
  const q=lighting.area[c.emitter],lights=[q,{...q,p:q.p.map((x,i)=>x+c.lightStep[i])}];
  lights.push(...lighting.area.filter((_,i)=>i!==c.emitter));
  const counts=[];
  for(const light of lights){
    index=0;
    const before=rows.length;
    solve({edits:[],lights:[{q:light,sign:1}]});
    counts.push((rows.length-before)/10)
  }
  const prefix=path.join(out,name);
  fs.writeFileSync(prefix+'.f64',Buffer.from(new Float64Array(rows).buffer));
  fs.writeFileSync(prefix+'.meta',JSON.stringify({counts,origin,cell}));
  console.log(name,rows.length/10)
}
