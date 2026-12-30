// Time the cold CPU field only. Excludes transport to the browser, GL and probes.
const fs=require('node:fs'),assert=require('node:assert/strict');
const {transportSolver}=require('../runtime/lighting/solver.mjs');
const {unpackCorrection}=require('../runtime/lighting/correction.mjs');
const {objectChanges,lightChanges}=require('../runtime/lighting/changes.mjs');
const {createScene}=require('../runtime/scene/state.mjs');

for(const name of Object.keys(require('./edits.json'))){
  const file=process.argv[2]+'/'+name;
  const data={...JSON.parse(fs.readFileSync(file+'.json','utf8')),views:[],
              ...JSON.parse(fs.readFileSync(file+'-move.linked','utf8'))};
  const {model}=createScene(data);
  const {lights}=lightChanges(model),edits=objectChanges(model);
  const {area,sun}=data.lighting,config={...data.occluders,area,sun};
  const unpack=[],solve=[];
  for(let i=0;i<3;i++){
    const a=performance.now();
    const resolved=unpackCorrection(data.correction,config.surfaces.side);
    const b=performance.now();
    const response=transportSolver(config)({edits,lights});
    const c=performance.now();
    assert.deepEqual(response.rgb,resolved.rgb);assert.deepEqual(response.patch,resolved.patch);
    unpack.push(+(b-a).toFixed(2));solve.push(+(c-b).toFixed(2))
  }
  console.log(JSON.stringify({name,unpackMs:unpack,coldSolveMs:solve}))
}
