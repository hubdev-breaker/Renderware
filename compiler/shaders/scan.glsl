// One rig row holds a probe or a signed delta of a rectangular emitter.
uniform highp sampler2D rig;
uniform highp sampler2DArray captures,finishMap;
uniform int scan,editCount,liveCount,focusID;
uniform bool customField,hasPlane;
vec4 entry(int j,int c){return texelFetch(rig,ivec2(c,j),0);}
// Rectangles are invisible from the camera, but visible in glossy reflections.
// Clip at the first opaque probe hit, as in the offline radiance compiler.
vec3 visibleEmitters(int first,int nRows){
  vec3 ray=P-eye,result=vec3(0.);
  for(int i=0;i<nRows;i++){
    int j=first+i;
    vec3 d=entry(j,0).xyz-eye,n=entry(j,1).xyz;
    float f=dot(ray,n);
    if(f>=-1.e-6)continue;
    float t=dot(d,n)/f;
    if(t<=0.||t>=1.)continue;
#ifdef PLANE_Z
    if(reflectionPass==1&&planeFrame(eye+t*ray).z<=PLANE_Z)continue;
#endif
    vec3 offset=t*ray-d,u=entry(j,3).xyz,v=entry(j,4).xyz;
    if(abs(dot(offset,u))<=dot(u,u)&&abs(dot(offset,v))<=dot(v,v))result+=entry(j,2).rgb;
  }
  return result;
}
float weightAt(int j){
  vec4 loc=entry(j,0);
  vec3 d=P-loc.xyz;
  float d2=dot(d,d);
  if(d2>=loc.w*loc.w || (entry(j,1).w<0.&&entry(j,2).w<0.))return 0.;
  vec3 outside=P-clamp(P,entry(j,1).xyz,entry(j,2).xyz);
  float a=.45+d2+40.*dot(outside,outside);
  float w=(1.-smoothstep(.68*loc.w,loc.w,sqrt(d2)))/(a*a);
  return w<1.e-7?0.:w;
}
#ifdef PROBES
// Use exactly the same lattice indices, smoothing and support as radiance().
float profileWeight(int j){
#if PROBES <= 4
  vec2 xy=clamp((P.xy-firstProbe)/pitch,vec2(0.),vec2(lattice-1));
  ivec2 a=min(ivec2(xy),max(lattice-2,ivec2(0)));
  vec2 t=smoothstep(vec2(0.),vec2(1.),xy-vec2(a));
#if PROBES == 2
  a.x=lattice.x/2;t.x=0.;
#endif
  float w=0.;
  for(int i=0;i<4;i++){
    ivec2 b=ivec2(i%2,i/2);
    ivec2 cell=min(a+b,lattice-1);
    if(probeID[cell.y*lattice.x+cell.x]==j){
      vec2 f=mix(1.-t,t,vec2(b));
      w+=f.x*f.y;
    }
  }
  return w;
#else
  int first=firstActive(P.y);
  return (j<first||j>=first+PROBES)?0.:denseWeight(j);
#endif
}
#endif
// x is the selected share, y the strongest index + 1, z the total weight.
vec3 probeStats(){
  float total=0.,target=0.,best=0.,id=0.;
#ifdef PROBES
  for(int j=0;j<liveCount;j++){
    float w=customField?weightAt(j):profileWeight(j);
    total+=w;
    if(j==focusID)target=w;
    if(w>best){id=float(j+1);best=w;}
  }
#else
  // A dedicated local panorama has no contribution from the probe grid.
  return vec3(0.,255.,0.);
#endif
  return vec3(target/max(total,1.e-8),id,total);
}
vec3 changes(vec3 n){
  vec3 sum=vec3(0.);
  for(int j=0;j<editCount;j++){
    int row=24+j;
    vec4 pos=entry(row,0),axis=entry(row,1),power=entry(row,2);
    vec3 d=pos.xyz-P;
    float r=max(.001,length(d));
    vec3 l=d/r;
    float facing=dot(axis.xyz,-l);
    if(facing<=0.||r>=power.w)continue;
    float flux=max(dot(n,l),0.)*facing*pos.w/(PI*r*r+pos.w);
    // 2x2 Gauss quadrature resolves width, height and roll in the near field.
    float blend=1.-smoothstep(2.,5.,r/max(.001,axis.w));
    if(blend>0.){
      vec3 u=entry(row,3).xyz*.577350269,v=entry(row,4).xyz*.577350269;
      float q=0.;
      for(int i=0;i<4;i++){
        vec3 b=d+(i<2?u:-u)+(i%2==0?v:-v);
        float b2=max(1.e-6,dot(b,b));
        q+=max(0.,dot(n,b))*max(0.,dot(axis.xyz,-b))/b2*pos.w/(4.*PI*b2+pos.w);
      }
      flux=mix(flux,q,blend);
    }
    if(flux<=0.)continue;
    float vis=1.;
#ifdef VOLUME_TRACE
    vec3 o=(P-gridOrigin)/voxel+n*1.3;
    float t=1.;
    for(int i=0;i<18&&t<r/voxel-1.5;i++){
      float h=textureLod(distances,(o+t*l)/gridDim,0.).r*31.875;
      if(any(greaterThan(power.xyz,vec3(0.))))h=updatedRange(o+t*l,h);
      vis=min(vis,smoothstep(.02,.55+sqrt(pos.w)*t/r,h));
      if(vis<.01)break;
      t+=max(.55,h*.85);
    }
#endif
    sum+=power.xyz*(vis*(1.-smoothstep(power.w*.78,power.w,r))*flux);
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
  if(scan==6||scan==8){
    vec3 w=probeStats();
    float field=0.;
#ifdef PROBES
    if(surface[k].w<=0.&&w.z>0.){
      float plane=hasPlane?planeMix(n,r):0.;
      if(plane<1.)field=(1.-plane)*mix(blockedField,1.,openCone(reflect(normalize(P-eye),n),n,r));
    }
#endif
    if(scan==8){
      float ratio=round(w.x*65535.);
      pixel=vec4(mod(ratio,256.),floor(ratio/256.),w.y,1.+round(254.*field))/255.;
      return true;
    }
    float a=clamp(w.x*field,0.,1.);
    vec3 hue=mix(vec3(.08,.19,.28),vec3(.08,.84,.98),smoothstep(0.,.25,a));
    hue=mix(hue,vec3(.27,1.,.62),smoothstep(.25,.5,a));
    hue=mix(hue,vec3(1.,.85,.25),smoothstep(.5,.75,a));
    hue=mix(hue,vec3(1.,.32,.17),smoothstep(.75,1.,a));
    vec3 lit=displayColor(base*energy);
    float y=dot(lit,vec3(.2126,.7152,.0722));
    c=mix(vec3(y)*.76,hue,.24+.60*smoothstep(0.,.08,a));
    if(w.z<=0.)c=vec3(.10,.075,.125)+y*.42;
  }
  pixel=vec4(c,1.);return true;
}
