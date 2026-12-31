import {touchesFace} from '../../contracts/capture.mjs';
import {lightChanges,objectChanges} from './changes.mjs';
import {unpackCorrection} from './correction.mjs';
import {limit} from '../../contracts/rig.mjs';
import {sub,norm} from '../../contracts/math.mjs';
import {createTransport} from './transport.mjs';

// Lighting consumes immutable scene revisions. Only completed fields and whole
// probe sets become visible. The output port owns storage and texture layout.
export function createLighting(model,assets,output,invalidate,enabled=false,launch){
  const {init,transforms}=model;
  const initial=assets.lighting,json=JSON.stringify;
  const faces=[
    [[1,0,0],[0,-1,0],[0,0,1]],[[-1,0,0],[0,1,0],[0,0,1]],
    [[0,1,0],[1,0,0],[0,0,1]],[[0,-1,0],[-1,0,0],[0,0,1]],
    [[0,0,1],[1,0,0],[0,-1,0]],[[0,0,-1],[1,0,0],[0,1,0]]
  ];
  let revision=0,editing=false,stale=false,active=null,custom=false;
  let edits=0,deltas=[],lastJob='',dirty=false;
  const queue=new Set(),captured=new Map(),ready=new Map();
  function invalidateScene(){revision++;invalidate()}
  const transport=createTransport(output.field,{...assets.occluders,area:initial.area,sun:initial.sun},invalidateScene,launch);
  // Only an explicitly enabled hybrid session prepares the static graph.
  // Preparation runs off the main thread and never publishes a correction.
  let disposed=false,cancelPrime=null;
  function prime(){
    cancelPrime?.();cancelPrime=null;
    if(!enabled||disposed||modified())return;
    const prepare=()=>{
      cancelPrime=null;
      if(enabled&&!disposed&&!modified())transport.warm()
    };
    if(typeof requestIdleCallback==='function'&&typeof cancelIdleCallback==='function'){
      const id=requestIdleCallback(prepare,{timeout:1200});
      cancelPrime=()=>cancelIdleCallback(id)
    }else if(typeof setTimeout==='function'&&typeof clearTimeout==='function'){
      const id=setTimeout(prepare,250);
      cancelPrime=()=>clearTimeout(id)
    }
  }
  function dispose(){
    if(disposed)return;
    disposed=true;enabled=false;active=null;
    cancelPrime?.();cancelPrime=null;
    ready.clear();queue.clear();cached.clear();captured.clear();
    transport.dispose()
  }
  function modified(){return !!(transforms.size||edits)}
  function running(){return enabled&&modified()&&transport.pending()}
  function applied(){return enabled&&!editing&&!stale&&modified()&&!transport.pending()&&transport.active()}
  let savedKey;
  function solve(){
    const objects=objectChanges(model);
    const key=modified()?json([objects,deltas.map(({q,sign})=>
      [sign,q.p,q.u,q.v,q.normal,q.radiance,q.gain])]):'';
    if(assets.correction&&savedKey===undefined)savedKey=key;
    stale=key!==lastJob;
    if(!stale||(!enabled&&key))return;
    lastJob=key;stale=false;
    transport.schedule(objects,deltas,key===savedKey?
      ()=>unpackCorrection(assets.correction,assets.occluders.surfaces.side):null)
  }
  function select(value){
    if(typeof value!=='boolean')throw TypeError('Expected a boolean');
    if(disposed||editing||value===enabled)return;
    enabled=value;prime();
    if(!enabled&&transport.park())lastJob='';
    if(modified()){solve();clearCaptures();upload()}
    invalidateScene()
  }
  function status(){
    const state=editing?'preview':!enabled?'off':!modified()?'baked':running()?'pending':applied()?'active':'partial';
    return {state,enabled,modified:modified(),remaining:queue.size+Number(!!active),
      captured:captured.size,custom,detail:transport.status(),revision}
  }
  function collect(){
    const {lights,probes}=lightChanges(model);
    deltas=lights;
    custom=initial.customCount!=null||probes;
    edits=deltas.length
  }
  function upload(){
    dirty=false;
    output.upload(model.state,deltas,captured);
    invalidateScene()
  }
  function parameters(){
    return {sources:model.state.lights.length,probes:model.state.probes.length,
      edits,applied:applied(),custom,useCaptures:!editing&&captured.size>0,tile}
  }
  function changed(phase,group){
    if(disposed)return;
    if(phase==='preview'){
      editing=true;
      if(group!=='assets')dirty=true;
      invalidateScene();return
    }
    editing=false;
    collect();solve();clearCaptures();upload()
  }
  function flush(){if(dirty){collect();upload()}}
  function schedule(i){
    if(disposed)return;
    if(!Number.isInteger(i)||!model.state.probes[i])return;
    if(active?.i===i)active=null;
    // A manual refresh must not expose a partly overwritten cube.
    if(captured.delete(i))upload();
    ready.delete(i);queue.add(i);invalidateScene()
  }
  function affected(points,extra=0){
    model.state.probes.forEach((q,i)=>{if(points.some(p=>norm(sub(q.p,p))<=q.radius+2+extra))schedule(i)})
  }
  function clearCaptures(){
    captured.clear();ready.clear();queue.clear();active=null;
    model.state.probes.forEach((q,i)=>{
      if(q.source<0||norm(sub(q.p,init.probes[q.source].p))>.00001)schedule(i)
    });
    for(const [i,t] of transforms)affected([t.p,init.assets[i].p],Math.max(t.radius,assets.draws[i][5]));
    if(edits)affected(deltas.map(({q})=>q.p))
  }
  // An edit changes visibility in a face only if the old or new bounds
  // intersect it. Other faces still receive the full change in irradiance.
  function geometryChanged(face){
    for(const [i,t] of transforms){
      if(touchesFace(face,...init.assets[i].p,assets.draws[i][5])||
         (!t.hidden&&touchesFace(face,...t.p,t.radius)))return true
    }
    return false
  }
  function next(){
    if(editing||running())return null;
    if(!active){
      const i=queue.values().next().value;
      if(i===undefined)return null;
      queue.delete(i);active={i,f:0}
    }
    const {i,f}=active,[F,R,U]=faces[f];
    const probe=model.state.probes[i];
    const relative=applied()&&probe.source>=0&&norm(sub(probe.p,init.probes[probe.source].p))<=.00001;
    const face={F,R,U,eye:probe.p};
    const stage=relative?(geometryChanged(face)?4:2):1;
    tile=probe.source*6+f;
    return {i,f,tile,...face,stage,needsRest:stage===4&&!cached.has(tile)}
  }
  // Immutable rest faces are keyed by original probe, not the current row.
  // The most expensive second pass is paid once per face and bake resolution.
  const cached=new Set();
  let tile=-1;
  function atlasChanged(){
    cached.clear();
    if(modified()||custom||captured.size||active){clearCaptures();upload()}
  }
  function rememberRest(key){cached.add(key)}
  function end({i,stage}){
    if(++active.f===6){
      ready.set(i,i+(stage>1?limit:0));active=null;
      // Present whole revisions together. Mip generation touches every face.
      if(!queue.size){
        output.finish();
        for(const [id,layer] of ready)captured.set(id,layer);
        ready.clear();upload()
      }
      return true
    }
    return false
  }
  collect();
  try{
    if(assets.variant){solve();clearCaptures()}
    upload();prime()
  }catch(e){dispose();throw e}
  const hasWork=()=>dirty||(!editing&&!running()&&(!!active||queue.size>0));
  return {dispose,changed,select,status,applied,hasWork,flush,schedule,parameters,next,rememberRest,end,atlasChanged}
}
