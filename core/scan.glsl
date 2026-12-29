// 24 probe records followed by signed contributions from edited emitters.
uniform highp sampler2D rig;
uniform highp sampler2DArray captures,finishMap;
uniform int scan,drawID,editCount,liveCount,focusID;
uniform bool customField;
vec4 entry(int j,int c){return texelFetch(rig,ivec2(c,j),0);}
float weightAt(int j){
  vec4 loc=entry(j,0);
  vec3 d=P-loc.xyz;
  vec3 outside=P-clamp(P,entry(j,1).xyz,entry(j,2).xyz);
  float a=.45+dot(d,d)+40.*dot(outside,outside);
  return (1.-smoothstep(.68*loc.w,loc.w,length(d)))/(a*a);
}
vec3 changes(vec3 n){
  vec3 sum=vec3(0.);
  for(int j=0;j<editCount;j++){
    vec4 pos=entry(24+j,0),axis=entry(24+j,1),power=entry(24+j,2);
    vec3 d=pos.xyz-P;
    float r=max(.001,length(d));
    vec3 l=d/r;
    float flux=max(dot(n,l),0.)*max(dot(axis.xyz,-l),0.);
    if(flux<=0.||r>=power.w)continue;
    float vis=1.;
#ifdef VOLUME_TRACE
    vec3 o=(P-gridOrigin)/voxel+n*1.3;
    float t=1.;
    for(int i=0;i<18&&t<r/voxel-1.5;i++){
      float h=textureLod(distances,(o+t*l)/gridDim,0.).r*31.875;
      vis=min(vis,smoothstep(.02,.55+sqrt(pos.w)*t/r,h));
      if(vis<.01)break;
      t+=max(.55,h*.85);
    }
#endif
    sum+=power.xyz*(vis*(1.-smoothstep(power.w*.78,power.w,r))*flux*pos.w/(3.141593*r*r+pos.w));
  }
  return sum;
}
bool inspect(vec3 base,vec3 n,float r,vec3 energy){
  if(scan<=0)return false;
  vec3 c=vec3(0.);
  if(scan==1)c=pow(max(base,vec3(0.)),vec3(1./2.2));
  if(scan==2)c=.5+.5*n;
  if(scan==3)c=vec3(r);
  if(scan==4||scan==5)c=displayColor(energy);
  if(scan==6){
    float total=0.,target=0.;
    for(int j=0;j<liveCount;j++){
      float w=weightAt(j);
      total+=w;
      if(j==focusID)target=w;
    }
    c=mix(vec3(.03,.06,.09),vec3(.16,.96,.76),sqrt(target/max(total,.0000001)))*(.52+.48*abs(dot(n,normalize(eye-P))));
  }
  if(scan==7)c=vec3(float(drawID%256),float(drawID/256),float(k))/255.;
  pixel=vec4(c,1.);return true;
}
