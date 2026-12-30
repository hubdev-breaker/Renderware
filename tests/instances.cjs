'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict');
const {createFrame}=require('../runtime/scene/frame.mjs');
const {createScene}=require('../runtime/scene/state.mjs');
const {createSession}=require('../runtime/session.mjs');
const {transportSolver}=require('../runtime/lighting/solver.mjs');
const {unpackCorrection}=require('../runtime/lighting/correction.mjs');

function close(a,b){assert(a.every((v,i)=>Math.abs(v-b[i])<1e-9))}
const frame=createFrame({origin:[4,-2,3],yaw:90});
close(frame.worldPoint([1,2,3]),[2,-1,6]);
close(frame.worldVector([0,1,0]),[-1,0,0]);
assert.throws(()=>createFrame({yaw:Infinity}));
for(const [name,c] of Object.entries(require('./edits.json'))){
  const html=fs.readFileSync('dist/'+name+'.html','utf8');
  const data=JSON.parse(html.split('const assets=')[1].split(';\n')[0]);
  const {commands}=createScene(data);
  const base=commands.exportRig();
  const i=data.catalog.findIndex(row=>row.label===c.object),pos=data.draws[i].slice(2,5);
  const cfg={...data.occluders,area:data.lighting.area,sun:data.lighting.sun};
  for(const yaw of [0,90,180,37.5,-67,360]){
    const space=createFrame({origin:[-207,350,1.75],yaw});
    for(const {pose:[x,y,z,a,b]} of data.views){
      const p=space.worldPose({x,y,z,a,b}),q=space.localPose(p);
      close([x,y,z,a,b],[q.x,q.y,q.z,q.a,q.b]);
      close(space.worldVector([Math.sin(a),Math.cos(a),0]),[Math.sin(p.a),Math.cos(p.a),0]);
    }
    for(const {p} of [...base.lights,...base.probes])close(space.localPoint(space.worldPoint(p)),p);
    const sun=cfg.sun.L;
    close(space.localVector(space.worldVector(sun)),sun)
  }
  let worker,launched=0,written=null,jobs=0,job;
  const field={clear(){written=null},publish(r){written=r}};
  const noop=()=>{},output={field,upload:noop,finish:noop};
  function launch(){
    launched++;
    return worker={postMessage(j){if(!j.config){jobs++;job=j}},terminate:noop}
  }
  const test=createSession(data,output,noop,true,launch);
  const canon=test.controls.scene;
  // Order differences must not feed hundreds of artificial signed edits to GL.
  const reordered=JSON.parse(JSON.stringify(base,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)?
    Object.fromEntries(Object.entries(v).reverse()):v));
  canon.importRig(reordered);
  assert.equal(test.controls.status().state,'baked');assert.equal(test.controls.status().remaining,0);
  assert.equal(test.lighting.parameters().custom,false);assert.equal(launched,0);
  const local=structuredClone(reordered);
  local.objects=[{name:c.object,pivot:pos,p:pos.map((v,j)=>v+c.objectStep[j]),rotation:[0,0,0],scale:[1,1,1]}];
  canon.importRig(local);
  assert.equal(job.edits.length,1);assert.equal(job.lights.length,0);assert.equal(jobs,1);
  const pending=job;
  canon.reset();worker.onmessage({data:{id:pending.id,rgb:new Float32Array(1)}});
  assert.equal(written,null);
  const only=structuredClone(reordered);
  only.probes[0].p[0]+=.25;
  const probe=createSession({...data,variant:only},output,noop,true,launch);
  assert.equal(probe.controls.status().remaining,1);
  assert.equal(probe.lighting.next().stage,1);assert.equal(jobs,1);
  if(process.argv[2]){
    const root=process.argv[2]+'/'+name;
    const solve=transportSolver(cfg);
    for(const key of ['off','color','light','move','remove']){
      const extra=JSON.parse(fs.readFileSync(root+'-'+key+'.linked','utf8'));
      const original=launched;
      const start=performance.now();
      const saved=createSession({...data,...extra},output,noop,true,launch);
      const ms=performance.now()-start;
      assert.equal(launched,original);
      const status=saved.controls.status();
      assert.equal(status.state,'active');assert(status.remaining>0);
      const resolved=written;
      assert(!saved.controls.scene.history().undo);
      const live=createSession({...data,variant:extra.variant},output,noop,true,launch);
      assert.equal(live.controls.status().state,'pending');
      const geom=['move','remove'].includes(key);
      assert.equal(job.edits.length,geom?1:0);assert.equal(job.lights.length,geom?0:2);
      const t=performance.now(),result=solve(job),solveMs=performance.now()-t;
      worker.onmessage({data:{...result,id:job.id}});
      assert.equal(live.controls.status().state,'active');
      assert.deepEqual(written.rgb,resolved.rgb);assert.deepEqual(written.patch,resolved.patch);
      for(const k of ['lo','size','shape'])assert.deepEqual(written[k]??null,resolved[k]??null);
      // Cache only faces requiring a visibility pair. Saved and live
      // changes must render exactly the same sequence, even on removal.
      function phases(lighting){
        const list=[];
        for(let tile;(tile=lighting.next());){
          assert.equal(tile.needsRest,tile.stage===4);
          list.push([tile.i,tile.f,tile.stage]);
          if(tile.needsRest)lighting.rememberRest(tile.tile);
          lighting.end(tile);
          assert(list.length<=6*base.probes.length)
        }
        assert(list.length>0 && list.length%6===0);
        return list
      }
      const faces=phases(saved.lighting);
      assert.deepEqual(faces,phases(live.lighting));
      assert(faces.some(t=>t[2]===2));
      assert.equal(faces.some(t=>t[2]===4),geom);
      console.log(name,key,'probe faces',faces.length,'reference passes',faces.filter(t=>t[2]===4).length);
      const reference=JSON.parse(fs.readFileSync(root+'-'+key+'.job','utf8'));
      assert.equal(Buffer.from(resolved.rgb.buffer).toString('base64'),reference.rgb);
      if(geom)assert.equal(Buffer.from(resolved.patch).toString('base64'),reference.patch);
      const s=saved.controls.scene;
      s.preview('lights',0,'gain',.56);s.commit();
      const last=job.id,prior=jobs;
      s.undo();
      worker.onmessage({data:{id:last,rgb:new Float32Array(1)}});
      assert.equal(saved.controls.status().state,'active');assert.equal(jobs,prior);
      assert.deepEqual(written.rgb,resolved.rgb);
      assert.throws(()=>unpackCorrection({...extra.correction,atlas:''},cfg.surfaces.side));
      console.log(name,key,JSON.stringify({loadMs:+ms.toFixed(2),solveMs:+solveMs.toFixed(2)}))
    }
  }
  console.log(name,'PASS: frames, lights, probes, identity and cancellation')
}
