import {transformMath,dot,unit,norm,sub} from './math.mjs';

export const limit=24;
const math=transformMath();
export function decodeRig(r,title,catalog,init){
  if(![1,2].includes(r.version)||r.scene!==title)throw Error();
  const vector=a=>Array.isArray(a)&&a.length===3&&a.every(x=>Number.isFinite(x)&&Math.abs(x)<=1e5);
  for(const [key,fields] of [['lights',['p','u','v','normal','radiance']],['probes',['p','lo','hi']]]){
    if(!Array.isArray(r[key])||r[key].length>limit)throw Error();
    const seen=new Set();
    for(const q of r[key]){
      if(!Number.isInteger(q.source)||q.source< -1||q.source>=init[key].length)throw Error();
      if(q.source>=0&&seen.has(q.source))throw Error();
      seen.add(q.source);
      if(!fields.every(k=>vector(q[k])))throw Error();
      if(key==='lights'){
        if(Math.abs(dot(unit(q.u),unit(q.v)))>1e-4||dot(math.cross(unit(q.v),unit(q.u)),unit(q.normal))<.9999)throw Error();
        if(!Number.isFinite(q.gain)||q.gain<0||q.gain>6||Math.min(...q.radiance)<0||Math.min(norm(q.u),norm(q.v),norm(q.normal))<.00001)throw Error()
      }else if(!Number.isFinite(q.radius)||q.radius<=0||q.radius>100||q.lo.some((x,i)=>x>=q.hi[i]))throw Error()
    }
  }
  const items=JSON.parse(JSON.stringify(init.assets)),used=new Set();
  if(r.version===2){
    if(!Array.isArray(r.objects)||r.objects.length>items.length)throw Error();
    for(const {name,p,pivot,rotation,scale,hidden=false} of r.objects){
      const i=catalog.findIndex(a=>a.label===name);
      if(i<0||used.has(i)||![p,pivot,rotation,scale].every(vector)||norm(sub(pivot,items[i].p))>.002||
         scale.some(x=>x<.01||x>100))throw Error();
      if(typeof hidden!=='boolean')throw Error();
      used.add(i);items[i]={p,rotation,scale,...(hidden?{hidden:true}:{})}
    }
  }
  const lights=r.lights.map(({p,u,v,normal,radiance,source,gain})=>({p,u,v,normal,radiance,source,gain}));
  const probes=r.probes.map(({p,lo,hi,source,radius})=>({p,lo,hi,source,radius}));
  return {assets:items,lights,probes}
}
export function encodeRig(state,base,indices,title,catalog){
  const objects=Array.from(indices,i=>({name:catalog[i].label,pivot:base.assets[i].p,...state.assets[i]}));
  return JSON.parse(JSON.stringify({version:2,scene:title,objects,lights:state.lights,probes:state.probes}))
}
