vec3 sampleLive(vec3 d,int id,float rough){
  vec3 a=abs(d);vec2 st;int face;
  if(a.x>=max(a.y,a.z)){face=d.x>0.?0:1;st=vec2(-sign(d.x)*d.y,d.z)/a.x;}
  else if(a.y>=a.z){face=d.y>0.?2:3;st=vec2(sign(d.y)*d.x,d.z)/a.y;}
  else{face=d.z>0.?4:5;st=vec2(d.x,-sign(d.z)*d.y)/a.z;}
  vec3 e=textureLod(captures,vec3(st*.5+.5,float(6*id+face)),rough*5.).rgb;
  return e*e*16.;
}
vec3 fieldSample(vec3 ray,float band,float rough){
  if(!customField)return radiance(ray,band,rough);
  vec3 invRay=1./mix(min(ray,vec3(-1e-5)),max(ray,vec3(1e-5)),step(vec3(0.),ray));
  vec3 sum=vec3(0.);
  float total=0.;
  for(int j=0;j<liveCount;j++){
    float w=weightAt(j);
    if(w<=0.)continue;
    vec4 loc=entry(j,0),lo=entry(j,1),hi=entry(j,2);
    vec3 q=max((lo.xyz-P)*invRay,(hi.xyz-P)*invRay);
    vec3 dir=normalize(P-loc.xyz+ray*max(0.,min(q.x,min(q.y,q.z)))+1.e-6);
    if(hi.w>=0.)sum+=w*sampleLive(dir,int(hi.w),rough);
    else{
      vec2 uv=vec2(atan(dir.y,dir.x)*.5,asin(clamp(dir.z,-1.,1.)))/PI+.5;
      sum+=w*sampleBand(uv,lo.w,band);
    }
    total+=w;
  }
  return sum/max(total,1.e-8);
}
uniform float curve;
// Cross-bilateral reconstruction in linear light, attenuated at sharp boundaries.
vec3 illumination(vec2 st){
  vec3 c=texture(light,st).rgb;
  vec2 d=1.4/vec2(textureSize(light,0));
  float exponent=curve>1.?10.:5.;
  vec3 y=exp2(c*exponent)-1.;
  vec3 sum=y;float total=1.;
  for(int j=0;j<4;j++){
    vec2 s=j<2?vec2(d.x,0.):vec2(0.,d.y);
    vec3 p=exp2(texture(light,st+(j%2==0?s:-s)).rgb*exponent)-1.;
    vec3 delta=(p-y)/(.036*max(1.,curve)+.17*y);
    float w=.8/(1.+dot(delta,delta));
    sum+=p*w;total+=w;
  }
  return sum/(total*max(curve,1.));
}
