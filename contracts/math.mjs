// Column vectors. X, Y and Z angles compose as Rz Ry Rx, as in the offline compiler.
export function transformMath(){
  const rad=Math.PI/180,axes=[[1,0,0],[0,1,0],[0,0,1]];
  const cross=(a,b)=>a.map((_,i)=>a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3]);
  const apply=(matrix,v)=>v.map((_,i)=>v.reduce((s,k,j)=>s+k*matrix[j][i],0));
  function rotation(angles){
    const [x,y,z]=angles.map(a=>a*rad),a=Math.cos(x),b=Math.sin(x),c=Math.cos(y),d=Math.sin(y),e=Math.cos(z),f=Math.sin(z);
    return [[e*c,f*c,-d],[e*d*b-f*a,f*d*b+e*a,c*b],[e*d*a+f*b,f*d*a-e*b,c*a]]
  }
  function euler([u,v,z]){
    const h=Math.hypot(u[0],u[1]);
    return [h>1e-7?Math.atan2(v[2],z[2]):0,Math.atan2(-u[2],h),
      h>1e-7?Math.atan2(u[1],u[0]):Math.atan2(-v[0],v[1])].map(t=>t/rad)
  }
  function basis(q){return q.u?[unit(q.u),unit(q.v),mul(unit(q.normal),-1)]:rotation(q.rotation)}
  return {axes,cross,rotation,euler,basis,apply}
}
export const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
export const sub=(a,b)=>a.map((x,i)=>x-b[i]);
export const add=(a,b)=>a.map((x,i)=>x+b[i]);
export const mul=(a,k)=>a.map(x=>x*k);
export const dot=(a,b)=>a.reduce((n,x,i)=>n+x*b[i],0);
export const norm=a=>Math.hypot(...a);
export const unit=a=>mul(a,1/Math.max(1e-12,norm(a)));
