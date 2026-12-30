// Sample actual area-light visibility decisions from both solvers, in the
// unmodified geometry. Run after tests/compare.py, passing work and old dirs.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const cases=require('./edits.json'),work=process.argv[2],old=process.argv[3];
function collect(core,cfg,lights){
  const text=fs.readFileSync(core?path.join(core,'hybrid.js'):'runtime/lighting/solver.mjs','utf8').replace('export function','function');
  // Tap the result of the existing test. Fail if the implementation changes.
  const tapped=text.replace(/if\(((?:d>[0-9.]+&&)?trace\(grid,[^;]+?d-[0-9.]+(?:,true)?\)>=0)\)continue;/,
    'if(record(x,y,z,a,b,c,t,$1))continue;');
  assert.notEqual(text,tapped);
  let rows=[],index=0;
  const record=(x,y,z,a,b,c,t,blocked)=>{
    if(index++%13===0)rows.push([x,y,z,a,b,c,...t,Number(blocked)]);
    return blocked
  };
  const solve=Function('record',tapped+';return transportSolver')(record)(cfg);
  return lights.map(q=>{
    rows=[];index=0;
    solve({edits:[],lights:[{q,sign:1}]});
    assert(rows.length>0);return rows
  })
}
for(const [name,c] of Object.entries(cases)){
  const {lighting,occluders}=JSON.parse(fs.readFileSync(path.join(work,'final',name+'.json'),'utf8'));
  const {cell,origin}=occluders,cfg={...occluders,area:lighting.area,sun:lighting.sun};
  const q=lighting.area[c.emitter],lights=[q,{...q,p:q.p.map((x,i)=>x+c.lightStep[i])}];
  lights.push(...lighting.area.filter((_,i)=>i!==c.emitter));
  const baseline=JSON.parse(fs.readFileSync(path.join(work,'legacy',name+'.json'),'utf8'));
  const previous=collect(path.join(old,'core'),{...cfg,...baseline.occluders},lights);
  const current=collect(null,cfg,lights);
  const data=current.map((rows,test)=>{
    assert.equal(rows.length,previous[test].length);
    return rows.map((r,i)=>{
      const prev=previous[test][i];
      for(let j=0;j<9;j++)assert.equal(prev[j],r[j]);
      return [...r.slice(0,9),prev[9],r[9]]
    })
  });
  console.log(name,data.map(r=>r.length));
  fs.writeFileSync(path.join(work,name+'.rays'),JSON.stringify({cell,origin,data}))
}
