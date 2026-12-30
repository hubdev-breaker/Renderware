import {clamp} from '../contracts/math.mjs';

export function createMotion(nav={}){
  const route=nav.route||[];
  const blockers=nav.boxes||[];
  const stride=blockers.reduce((step,b)=>Math.min(step,Math.max(.005,b[4])),.04);
  function outside(x,y){
    if(nav.bounds){
      const [x0,x1,y0,y1]=nav.bounds;
      if(x<x0||x>x1||y<y0||y>y1)return true
    }
    for(const [a,b,c,d,r] of blockers){
      const u=x-clamp(x,a,b),v=y-clamp(y,c,d);
      if(r===0 ? u===0&&v===0 : u*u+v*v<r*r-1e-12)return true
    }
    return false
  }
  function move(p,dx,dy,dz){
    const steps=Math.max(1,Math.ceil(Math.hypot(dx,dy,dz)/stride));
    for(let i=0;i<steps;i++){
      const ox=p.x,oy=p.y,oz=p.z;
      p.x+=dx/steps;p.y+=dy/steps;p.z+=dz/steps;
      if(nav.bounds){
        const [x0,x1,y0,y1,z0,z1]=nav.bounds;
        p.x=clamp(p.x,x0,x1);p.y=clamp(p.y,y0,y1);p.z=clamp(p.z,z0,z1)
      }
      // A projection at a corner can push the camera back inside an earlier
      // obstacle. Commit only a feasible lateral displacement.
      let touched=false;
      for(let j=0;j<4;j++){
        let changed=false;
        for(const [a,b,c,d,r] of blockers){
          const x=clamp(p.x,a,b),y=clamp(p.y,c,d),u=p.x-x,v=p.y-y;
          const q=u*u+v*v;
          if(q>0&&q>=r*r)continue;
          touched=changed=true;
          if(q===0){p.x=ox;p.y=oy;break}
          const scale=r/Math.sqrt(q);
          p.x=x+u*scale;p.y=y+v*scale
        }
        if(!changed)break
      }
      if(touched&&outside(p.x,p.y)){
        if(!outside(p.x,oy))p.y=oy;
        else if(!outside(ox,p.y))p.x=ox;
        else {p.x=ox;p.y=oy}
      }
      for(const [x0,x1,y0,y1,h] of nav.ceilings||[]){
        if(p.x>x0&&p.x<x1&&p.y>y0&&p.y<y1&&p.z>h){
          if(oz>h){p.x=ox;p.y=oy}else p.z=h
        }
      }
    }
  }
  function tourAt(t){
    let i=1;while(i<route.length-1&&t>route[i][0])i++;
    const A=route[i-1],B=route[i];
    let u=clamp((t-A[0])/(B[0]-A[0]),0,1);u=u*u*(3-2*u);
    const [,x,y,z,a,b]=A.map((v,j)=>v+(B[j]-v)*u);
    return {x,y,z,a,b}
  }
  return {route,tourAt,outside,move}
}
