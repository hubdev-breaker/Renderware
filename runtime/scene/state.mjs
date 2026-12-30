import {limit,decodeRig,encodeRig} from '../../contracts/rig.mjs';
import {sub,add,mul,norm} from '../../contracts/math.mjs';
import {object,update} from './transforms.mjs';
import {catalogFor} from './catalog.mjs';

function freeze(value){
  if(value&&typeof value==='object'&&!Object.isFrozen(value)){
    for(const item of Object.values(value))freeze(item);
    Object.freeze(value)
  }
  return value
}
const copy=x=>JSON.parse(JSON.stringify(x));
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);

// Immutable rows are shared across revisions. Only the changed row and its list
// are replaced during a drag. The mutable acceleration index stays private.
export function createScene(assets,onChange=()=>{}){
  const initial=assets.lighting,{title}=assets;
  const {rows,material}=catalogFor(assets);
  const catalog=freeze(copy(rows)),views=freeze(assets.views.map(v=>({label:v.label})));
  const init=freeze(copy({
    assets:assets.draws.map(d=>({p:d.slice(2,5),rotation:[0,0,0],scale:[1,1,1]})),
    lights:initial.area.map((q,i)=>({...q,source:i,gain:1})),
    probes:initial.probes.slice(0,initial.customCount??initial.probes.length).map((q,i)=>({...q,source:i,radius:q.radius??Math.max(1,norm(sub(q.hi,q.lo))*.68)}))
  }));
  if(initial.area.length>limit||init.probes.length>limit)throw Error('Máximo de 24 luzes de área e 24 sondas.');
  const transforms=new Map(),past=[],future=[];
  let current=init,before=null;
  function rebuild(i){
    const row=current.assets[i];
    if(same(row,init.assets[i]))transforms.delete(i);
    else transforms.set(i,freeze({...object(row,assets.draws[i][5]),hidden:!!row.hidden}))
  }
  if(assets.variant){
    current=freeze(copy(decodeRig(assets.variant,title,catalog,init)));
    current.assets.forEach((_,i)=>rebuild(i))
  }
  const startState=current;
  function check(group,i){
    if(!['assets','lights','probes'].includes(group)||!Number.isInteger(i)||!current[group][i])throw RangeError('Unknown selection')
  }
  function preview(group,i,action,input){
    check(group,i);
    const list=current[group].slice();
    const start=action==='spin'&&before?before:current;
    list[i]=freeze(update(group,start[group][i],action,input));
    before??=current;
    current=Object.freeze({...current,[group]:Object.freeze(list)});
    if(group==='assets')rebuild(i);
    onChange('preview',group)
  }
  function remember(old){
    past.push(old);if(past.length>40)past.shift();
    future.length=0
  }
  function commit(){
    if(!before)return;
    if(!same(before,current))remember(before);
    before=null;onChange('commit')
  }
  function restore(next){
    const old=current;current=freeze(next);before=null;
    if(old.assets!==current.assets)current.assets.forEach((q,i)=>{if(q!==old.assets[i])rebuild(i)});
    onChange('commit')
  }
  function cancel(){if(before)restore(before)}
  function replace(next){
    if(before)throw Error('Finish the current edit first');
    if(same(current,next))return;
    remember(current);restore(next)
  }
  function history(from,to){
    if(before||!from.length)return;
    to.push(current);restore(from.pop())
  }
  function importRig(r){
    const checked=decodeRig(r,title,catalog,init);
    replace(copy(checked))
  }
  function exportRig(){return encodeRig(current,init,transforms.keys(),title,catalog)}
  function addItem(group,{eye,F,R,U,shift,scale}){
    if(!['lights','probes'].includes(group)||current[group].length>=limit)throw RangeError('Invalid group or full');
    const p=add(eye,mul(add(F,add(mul(R,-shift[0]/scale[0]),mul(U,-shift[1]/scale[1]))),1.35));
    const row=group==='lights'?
      {p,u:mul(R,.26),v:mul(U,.26),normal:[...F],radiance:[14,11,8],gain:1,source:-1}:
      {p,lo:add(p,[-2,-2,-1.5]),hi:add(p,[2,2,1.5]),radius:3.4,source:-1};
    const rig=exportRig();
    rig[group].push(row);decodeRig(rig,title,catalog,init);
    replace({...current,[group]:[...current[group],row]});
    return current[group].length-1
  }
  function remove(group,i){
    check(group,i);
    if(group==='assets'){preview(group,i,'hidden',true);commit();return}
    replace({...current,[group]:current[group].filter((_,j)=>i!==j)})
  }
  const commands=Object.freeze({title,catalog,views,material,limit,
    maxBytes:131072+catalog.length*640,snapshot:()=>current,
    history:()=>({undo:!!past.length,redo:!!future.length}),
    preview,commit,cancel,importRig,exportRig,add:addItem,remove,
    reset:()=>replace(startState),undo:()=>history(past,future),redo:()=>history(future,past)});
  const index=Object.freeze({get:i=>transforms.get(i),get size(){return transforms.size},
    [Symbol.iterator]:()=>transforms.entries()});
  return {commands,model:Object.freeze({init,get state(){return current},transforms:index})}
}
