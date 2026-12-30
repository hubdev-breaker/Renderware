import {transformMath,mul,norm,unit,add,sub,clamp} from '../../contracts/math.mjs';

const math=transformMath(),{rotation,euler}=math;
function resize(q,s){
  if(q.u){q.u=mul(unit(q.u),s[0]*.5);q.v=mul(unit(q.v),s[1]*.5)}
  else if(q.lo)q.radius=s[0];
  else q.scale=s
}
function orient(q,matrix){
  if(q.u){
    q.u=mul(matrix[0],norm(q.u));q.v=mul(matrix[1],norm(q.v));q.normal=mul(matrix[2],-1)
  }else q.rotation=euler(matrix)
}
export function object(q,radius){
  const r=rotation(q.rotation);
  const matrix=r.map((v,i)=>mul(v,q.scale[i])),normal=r.map((v,i)=>mul(v,1/q.scale[i]));
  return {p:q.p,matrix:matrix.flat(),normal:normal.flat(),radius:radius*Math.max(...q.scale)}
}

// Calculate one new record. Existing rows and the baked pivot never change.
export function update(group,original,action,input){
  const q={...original};
  function vector(n){
    if(!Array.isArray(input)||input.length!==n||!input.every(Number.isFinite))throw Error('Invalid vector');
    return input.slice()
  }
  switch(action){
    case 'position':{
      const p=vector(3).map(x=>clamp(x,-10000,10000)),d=sub(p,q.p);
      if(q.lo){q.lo=add(q.lo,d);q.hi=add(q.hi,d)}
      q.p=p;break
    }
    case 'rotation':{
      if(q.lo)throw Error('Cannot rotate probe');
      const v=vector(3).map(x=>x%360);
      if(q.u)orient(q,rotation(v));else q.rotation=v;
      break
    }
    case 'spin':{
      if(q.lo)throw Error('Cannot rotate probe');
      const spin=rotation(vector(3).map(x=>x%360));
      orient(q,math.basis(original).map(axis=>math.apply(spin,axis)));
      break
    }
    case 'scale':
      resize(q,vector(q.u?2:q.lo?1:3).map(x=>clamp(x,q.lo ? .25 : .01,100)));
      break;
    case 'gain':
      if(group!=='lights'||!Number.isFinite(input)||input<0||input>6)throw Error('Invalid power');
      q.gain=input;break;
    case 'color':{
      if(group!=='lights')throw Error('Invalid emitter');
      const peak=Math.max(.01,...q.radiance);
      q.radiance=vector(3).map(x=>peak*clamp(x,0,1)**2.2);break
    }
    case 'hidden':
      if(group!=='assets'||typeof input!=='boolean')throw Error('Invalid visibility');
      if(input)q.hidden=true;else delete q.hidden;
      break;
    default:throw Error('Unknown operation')
  }
  return q
}
