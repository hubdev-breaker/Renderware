// The bake, collision cells, probes and sunlight share one local coordinate
// system. Z is up. A positive world rotation decreases camera azimuth.
export function createFrame({origin=[0,0,0],yaw=0}={}){
  if(!Array.isArray(origin)||origin.length!==3||!origin.every(Number.isFinite)||!Number.isFinite(yaw))
    throw RangeError('Invalid lighting frame');
  const [x,y,z]=origin,a=(yaw%360)*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
  const worldPoint=([u,v,w])=>[x+c*u-s*v,y+s*u+c*v,z+w];
  const localPoint=([u,v,w])=>[c*(u-x)+s*(v-y),c*(v-y)-s*(u-x),w-z];
  function pose(p,convert,angle){
    const [x,y,z]=convert([p.x,p.y,p.z]);
    return {...p,x,y,z,a:p.a+angle}
  }
  return Object.freeze({worldPoint,localPoint,
    worldVector:([u,v,w])=>[c*u-s*v,s*u+c*v,w],
    localVector:([u,v,w])=>[c*u+s*v,c*v-s*u,w],
    worldPose:p=>pose(p,worldPoint,-a),localPose:p=>pose(p,localPoint,a)})
}
