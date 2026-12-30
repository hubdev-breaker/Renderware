// Compare only the fields which affect light transport. Key order, UI labels
// and export metadata must never trigger an emitter or a reflection update.
const same=(a,b,fields)=>fields.every(k=>a[k].every((x,i)=>x===b[k][i]));
export function lightChanges({init,state}){
  const lights=[];
  for(const q of init.lights){
    const other=state.lights.find(x=>x.source===q.source);
    if(other&&other.gain===q.gain&&same(q,other,['p','u','v','normal','radiance']))continue;
    lights.push({q,sign:-1});
    if(other)lights.push({q:other,sign:1})
  }
  for(const q of state.lights)if(q.source<0)lights.push({q,sign:1});
  const probes=state.probes.length!==init.probes.length||state.probes.some((q,i)=>{
    const base=init.probes[i];
    return q.source!==i||base.radius!==q.radius||!same(q,base,['p','lo','hi'])
  });
  return {lights,probes}
}

export function objectChanges({init,transforms}){
  return Array.from(transforms,([i,t])=>[i,{p:t.p,matrix:t.matrix,normal:t.normal,
    hidden:t.hidden,pivot:init.assets[i].p}]).sort((a,b)=>a[0]-b[0])
}
