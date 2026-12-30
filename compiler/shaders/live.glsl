// Cube faces live in a 2D array. Reproject the filter footprint across
// dominant-axis ties and blend signed radiance in linear space.
vec3 faceLight(vec2 uv,int face,int id,float lod){
  vec3 e=textureLod(captures,vec3(uv*.5+.5,float(6*(id%24)+face)),lod).rgb;
#ifdef RW_HYBRID
  if(id>=24){
    e=(e*255.-128.)/127.;
    // Inverse of the signed ten-stop encoding in displayColor.
    return sign(e)*(exp2(abs(e)*log2(1025.))-1.)/16.;
  }
#endif
  return e*e*16.;
}
vec3 sampleLive(vec3 d,int id,float rough,vec3 rest){
  float side=float(textureSize(captures,0).x);
  float lod=clamp(rough*5.+log2(side/64.),0.,floor(log2(side)));
#ifdef RW_HYBRID
  if(id>=24)lod=clamp(log2(max(1.,side*rough*rough)),0.,floor(log2(side)));
#endif
  vec3 a=abs(d);
  float peak=max(a.x,max(a.y,a.z));
  float footprint=min(.25,exp2(lod)/side);
  vec3 w=smoothstep(vec3(1.-footprint),vec3(1.),a/max(peak,1.e-8));
  vec3 v=vec3(0.);
  if(w.x>0.)v+=w.x*faceLight(vec2(-sign(d.x)*d.y,d.z)/a.x,d.x>0.?0:1,id,lod);
  if(w.y>0.)v+=w.y*faceLight(vec2(sign(d.y)*d.x,d.z)/a.y,d.y>0.?2:3,id,lod);
  if(w.z>0.)v+=w.z*faceLight(vec2(d.x,-sign(d.z)*d.y)/a.z,d.z>0.?4:5,id,lod);
  v/=max(dot(w,vec3(1.)),1.e-8);
  return id>=24?max(vec3(0.),rest+v):v;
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
    vec2 uv=vec2(atan(dir.y,dir.x)*.5,asin(clamp(dir.z,-1.,1.)))/PI+.5;
    vec3 rest=lo.w<0.?vec3(0.):sampleBand(uv,lo.w,band);
    sum+=w*(hi.w>=0.?sampleLive(dir,int(hi.w),rough,rest):rest);
    total+=w;
  }
  return sum/max(total,1.e-8);
}
uniform float curve;
// The compiler reconstructs irradiance before encoding the atlas.
vec3 illumination(vec2 st){
  return (exp2(texture(light,st).rgb*10.)-1.)/curve;
}
