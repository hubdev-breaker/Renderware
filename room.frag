#version 300 es
precision highp float;
precision highp int;
precision highp sampler2DArray;
in vec3 P,N,albedo;
in vec2 uv,lm;
flat in int k;
uniform vec3 eye;
uniform bool diffuseOnly;
uniform sampler2D light,viewLut;
uniform sampler2DArray grain;
out vec4 pixel;

// Interpolate the view transform exported by the original Blender scene.
vec3 displayColor(vec3 linearRGB){
  vec3 t=47.*pow(clamp(linearRGB/16.,0.,1.),vec3(1./3.));
  vec2 xy=vec2((t.x+.5)/2304.,1.-(t.z+.5)/48.);
  vec2 a=xy+vec2(floor(t.y)/48.,0.);
  return mix(texture(viewLut,a).rgb,texture(viewLut,a+vec2(1./48.,0.)).rgb,fract(t.y));
}
uniform highp sampler2D environmentMap,shadowDepth,distances;
uniform bool noField;
// SCENE_DATA
const highp float PI=3.14159265359;
vec3 sampleBand(vec2 coord,float index,float band){
  vec2 tc=vec2(((1.+res.x*coord.x)/(res.x+2.)+band)/levels,
               (clamp(coord.y,.5/res.y,1.-.5/res.y)+index)/float(count));
  return exp2(textureLod(environmentMap,tc,0.).rgb*encoding)/16.-.0625;
}
// Interpolate in linear light. The ray-box intersection corrects parallax
// on architectural surfaces while the weights fade across shared portals.
vec3 radiance(vec3 ray,float roughness){
  vec3 result=vec3(0.);
  float total=0.,level=roughness*(levels-1.);
  vec3 invR=1./mix(min(ray,vec3(-1e-5)),max(ray,vec3(1e-5)),step(vec3(0.),ray));
  for(int i=0;i<count;i++){
    vec3 delta=P-origin[i];
    vec3 outside=P-clamp(P,lower[i],upper[i]);
    float d2=.65+dot(delta,delta)+40.*dot(outside,outside);
    float weight=1./(d2*d2);
    if(weight<.00001)continue;
    vec3 hit=max((lower[i]-P)*invR,(upper[i]-P)*invR);
    float travel=max(0.,min(min(hit.x,hit.y),hit.z));
    vec3 dir=normalize(delta+ray*travel+1.e-6);
    vec2 coord=vec2(atan(dir.y,dir.x)*.5,asin(clamp(dir.z,-1.,1.)))/PI+.5;
    vec3 x=sampleBand(coord,float(i),floor(level));
    vec3 y=sampleBand(coord,float(i),min(levels-1.,floor(level)+1.));
    result+=mix(x,y,fract(level))*weight;
    total+=weight;
  }
  return result/max(1.e-8,total);
}
float readSlice(vec2 uv,float z){
  vec2 layer=vec2(mod(z,8.),floor(z/8.));
  return textureLod(distances,(layer+uv)/vec2(8.,ceil(gridDim.z/8.)),0.).r*(255./8.);
}
// Trace the local reflected cone in units of one voxel. A continuous distance
// test suppresses reflections of emitters hidden behind adjacent geometry.
float openCone(vec3 ray,vec3 normal,float r){
  vec3 start=(P-gridOrigin)/voxel+normal*1.35;
  float t=1.,ao=1.;
  for(int j=0;j<7;j++){
    vec3 uvw=clamp(start+ray*t,vec3(.5),gridDim-.5);
    vec2 uv=uvw.xy/gridDim.xy;
    float z=uvw.z-.5;
    float d=mix(readSlice(uv,floor(z)),readSlice(uv,ceil(z)),fract(z));
    float coverage=smoothstep(.05,.75+r*r*t,d);
    ao=min(ao,mix(coverage,1.,smoothstep(5.,21.,t)));
    t+=max(.65,d*.85);
    if(t>21.||ao<.005)break;
  }
  return ao;
}
float visibility(float NoL){
  vec4 p=vec4(P,1.);
  vec3 st=vec3(dot(p,projection[0]),dot(p,projection[1]),dot(p,projection[2]));
  vec2 size=vec2(textureSize(shadowDepth,0));
  vec2 xy=st.xy*size-.5;
  ivec2 ij=ivec2(floor(xy));
  vec2 blend=fract(xy);
  float sum=0.;
  for(int i=0;i<4;i++){
    ivec2 o=ivec2(i&1,i>>1);
    vec2 rg=texelFetch(shadowDepth,clamp(ij+o,ivec2(0),ivec2(size)-1),0).rg;
    float z=dot(rg,vec2(256.,1.)/257.);
    vec2 w=mix(1.-blend,blend,vec2(o));
    sum+=w.x*w.y*step(z,st.z+bias/max(.12,NoL));
  }
  return sum;
}
float schlick(float f,float c){return f+(1.-f)*pow(1.-clamp(c,0.,1.),5.);}
vec3 solar(vec3 N,vec3 V,float NoV,float r,float f0){
  float nl=dot(N,sunL);
  if(nl<=0.)return vec3(0.);
  vec3 H=normalize(V+sunL);
  float nh=clamp(dot(N,H),0.,1.);
  float a=max(.002,r*r+sunRadius*.5),a2=a*a;
  float q=nh*nh*(a2-1.)+1.;
  float D=a2/(PI*q*q);
  float G=.5/max(.0001,nl*sqrt(NoV*NoV*(1.-a2)+a2)+NoV*sqrt(nl*nl*(1.-a2)+a2));
  return sunEnergy*(D*G*schlick(f0,dot(V,H))*nl*visibility(nl));
}
void main(){
  vec3 n=normalize(N+vec3(.000001)),v=normalize(eye-P);
  if(dot(n,v)<0.)n=-n;
  vec4 m=mapData[k],s=surface[k];
  vec3 tex=texture(grain,vec3(uv.x,1.-uv.y,m.x)).rgb;
  float h=dot(tex,vec3(.2126,.7152,.0722));
  vec3 base=m.w>0.?pow(tex,vec3(m.w)):albedo*albedo*max(0.,h*m.y+m.z);
  vec3 dx=dFdx(P),dy=dFdy(P);
  vec3 rx=cross(dy,n),ry=cross(n,dx);
  float det=dot(dx,rx);
  vec3 slope=(rx*dFdx(h)+ry*dFdy(h))*sign(det)/max(1e-10,abs(det));
  n=normalize(n-s.z*slope);
  vec3 lightmap=texture(light,lm).rgb;
  if(s.w>0.){pixel=vec4(displayColor(base*s.w),1.);return;}
  vec3 rgb=base*(exp2(lightmap*5.)-1.);
  if(!diffuseOnly){
    float nv=clamp(dot(n,v),.001,1.);
    float r=s.x;
    float F=s.y+(max(s.y,1.-r)-s.y)*pow(1.-nv,5.);
    vec3 ray=reflect(-v,n);
    vec3 env=noField?vec3(0.):radiance(ray,r)*openCone(ray,n,r);
    rgb=rgb*(1.-F)+F*env+solar(n,v,nv,r,s.y);
  }
  pixel=vec4(displayColor(rgb),1.);
}
