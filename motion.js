// +Y is forward at yaw 0. Values are metres, radians and seconds.
const walls=[
 [-4,-1.146,-2,7.64],[1.011,4,-2,7.64],[-4,4,-2,-.67],
 [-4,-2.60,7.5,16],[2.24,4,7.5,16],[-4,4,14.22,16],
 [-4,-.505,7.36,7.72],[.505,4,7.36,7.72],[-.54,-.435,7.63,8.69],[-.48,-.34,8.51,8.67],
 [-1.21,-.746,1.89,3.26],[-1.046,.96,13.78,14.32]
];
const props=[[-1.56,11.685,.645],[-1.778,10.875,.226]];
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function start(){return {x:.075,y:.11,z:1.43,a:-.034,b:-.13}}
function move(p,dx,dy,dz){
  const steps=Math.max(1,Math.ceil(Math.hypot(dx,dy)/.04));
  const push=(x,y,r)=>{
    const u=p.x-x,v=p.y-y,d=Math.hypot(u,v);
    if(d<r&&d>0){p.x+=u*(r/d-1);p.y+=v*(r/d-1)}
  };
  for(let i=0;i<steps;i++){
    p.x+=dx/steps;p.y+=dy/steps;
    for(let j=0;j<3;j++){
      for(const [a,b,c,d] of walls)push(clamp(p.x,a,b),clamp(p.y,c,d),.185);
      for(const [x,y,r] of props)push(x,y,r+.165)
    }
    const atDoor=Math.abs(p.x)<.73&&p.y>7.16&&p.y<7.94;
    if(atDoor&&p.z>1.99){p.y=p.y<7.55?7.16:7.94;continue}
    p.z=clamp(p.z+dz/steps,.40,atDoor?1.99:2.49)
  }
}
const route=[
 [0,.075,.11,-.034,-.13],[3,.22,2.1,-.62,-.23],[5.5,.12,3.64,.08,-.12],
 [8.9,0,6.72,.02,-.115],[11.3,.052,8.95,-.26,-.16],[15,.4,11,-1.13,-.34],
 [18,.65,12.39,-.54,-.27],[21,.32,12.64,1.36,-.155],[24,.52,11.46,3.04,-.18],
 [27.1,.1,8.99,3.19,-.14],[29.8,.01,6.72,3.15,-.11],[34,.18,2.97,3.36,-.13],
 [38,.04,.48,5.12,-.21],[40,.075,.11,Math.PI*2-.034,-.13]
];
function tourAt(time){
  let i=1;while(i<route.length-1&&time>route[i][0])i++;
  let A=route[i-1],B=route[i],u=clamp((time-A[0])/(B[0]-A[0]),0,1);
  u=u*u*(3-2*u);
  const [,x,y,a,b]=A.map((v,j)=>v+(B[j]-v)*u);
  return {x,y,a,b,z:1.43}
}
