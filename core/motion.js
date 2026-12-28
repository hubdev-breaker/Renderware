// World coordinates in metres, angles in radians. +Y faces forward at zero yaw.
const nav=assets.navigation,route=nav.route||[];
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function move(p,dx,dy,dz){
  const steps=Math.max(1,Math.ceil(Math.hypot(dx,dy,dz)/.04));
  for(let i=0;i<steps;i++){
    const prev={...p};
    p.x+=dx/steps;p.y+=dy/steps;p.z+=dz/steps;
    if(nav.bounds){
      const [x0,x1,y0,y1,z0,z1]=nav.bounds;
      p.x=clamp(p.x,x0,x1);p.y=clamp(p.y,y0,y1);p.z=clamp(p.z,z0,z1)
    }
    for(let j=0;j<3;j++){
      for(const [a,b,c,d,r] of nav.boxes||[]){
        const x=clamp(p.x,a,b),y=clamp(p.y,c,d),dist=Math.hypot(p.x-x,p.y-y);
        if(dist>=r)continue;
        if(!dist){p.x=prev.x;p.y=prev.y;continue}
        p.x=x+(p.x-x)*r/dist;p.y=y+(p.y-y)*r/dist
      }
    }
    for(const [x0,x1,y0,y1,h] of nav.ceilings||[]){
      if(p.x>x0&&p.x<x1&&p.y>y0&&p.y<y1&&p.z>h){
        if(prev.z>h){p.x=prev.x;p.y=prev.y}else p.z=h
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
