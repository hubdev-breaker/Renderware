// Column vectors. X, Y and Z angles compose as Rz Ry Rx, as in the offline compiler.
function transformMath(){
  const rad=Math.PI/180,axes=[[1,0,0],[0,1,0],[0,0,1]];
  const mul=(a,k)=>a.map(x=>x*k),norm=a=>Math.hypot(...a),unit=a=>mul(a,1/Math.max(norm(a),1e-12));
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
  function pointAt(q,ray){
    const z=mul(unit(ray),-1);
    let x=cross(q.v,z);
    if(norm(x)<1.e-7)x=cross(Math.abs(z[2])>.9?axes[1]:axes[2],z);
    x=unit(x);orient(q,[x,cross(z,x),z])
  }
  function object(q,radius){
    const r=rotation(q.rotation);
    const matrix=r.map((v,i)=>mul(v,q.scale[i])),normal=r.map((v,i)=>mul(v,1/q.scale[i]));
    return {p:q.p,matrix:matrix.flat(),normal:normal.flat(),radius:radius*Math.max(...q.scale)}
  }
  // Project a world direction using the derivative of the actual perspective divide.
  function direction(cam,pos,axis){
    const {eye,R,U,F,scale}=cam;
    const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),d=pos.map((x,i)=>x-eye[i]);
    const depth=dot(d,F),z=Math.max(.1,depth);
    const derivative=(b,w)=>(dot(axis,b)-(depth>.1?dot(d,b)/z:0)*dot(axis,F))*w/(2*z);
    const a=[derivative(R,innerWidth*scale[0]),derivative(U,-innerHeight*scale[1])];
    const pixels=innerWidth*scale[0]/(2*z);
    if(norm(a)<.12*pixels){
      // View-aligned axes need a separate handle. Up/right moves into the view.
      return mul([.7071,-.7071],pixels*(dot(axis,F)<0?-1:1))
    }
    return a
  }
  return {axes,cross,rotation,euler,basis,resize,orient,apply,pointAt,object,direction}
}
