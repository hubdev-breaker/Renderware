#version 300 es
precision highp float;
precision highp int;
precision highp sampler2DArray;
in vec3 P,N,albedo;
in vec2 uv;
centroid in vec2 lm;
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
uniform highp sampler2D environmentMap,sunVisibility;
uniform highp sampler3D distances;
uniform bool noField;
// SCENE_DATA
const highp float PI=3.14159265359;
vec3 sampleBand(vec2 coord,float index,float band){
#ifdef ADAPTIVE
  vec4 box=region[int(index)*int(levels)+int(band)];
  vec2 local=coord*box.zw;
  local.y=clamp(local.y,.5,box.w-.5);
  vec2 tc=(box.xy+local)/atlasSize;
#else
  vec2 tc=vec2(((1.+res.x*coord.x)/(res.x+2.)+band)/levels,
               (clamp(coord.y,.5/res.y,1.-.5/res.y)+index)/float(count));
#endif
  return exp2(textureLod(environmentMap,tc,0.).rgb*encoding)/16.-.0625;
}
// Parallax-corrected GGX lookup shared by all three compiled variants.
vec3 probe(int i,vec3 ray,vec3 invR,float band){
    vec3 delta=P-origin[i];
    vec3 hit=max((lower[i]-P)*invR,(upper[i]-P)*invR);
    float travel=max(0.,min(min(hit.x,hit.y),hit.z));
    vec3 dir=normalize(delta+ray*travel+1.e-6);
    vec2 coord=vec2(atan(dir.y,dir.x)*.5,asin(clamp(dir.z,-1.,1.)))/PI+.5;
    return sampleBand(coord,float(i),band);
}
#if PROBES <= 4
vec3 rowLight(int row, float x,vec3 ray,vec3 invR,float band){
    int start=row*lattice.x;
#if PROBES == 2
    return probe(probeID[start+lattice.x/2],ray,invR,band);
#else
    int col=min(int(x),lattice.x-2);
    int a=probeID[start+col],b=probeID[start+col+1];
    vec3 left=probe(a,ray,invR,band);
    if(a==b)return left;
    return mix(left,probe(b,ray,invR,band),smoothstep(0.,1.,x-float(col)));
#endif
}
#endif
vec3 radiance(vec3 ray,float band){
  vec3 invR=1./mix(min(ray,vec3(-1e-5)),max(ray,vec3(1e-5)),step(vec3(0.),ray));
#if PROBES <= 4
  // Stable world-space interpolation, with no frame-to-frame ranking.
  vec2 xy=clamp((P.xy-firstProbe)/pitch,vec2(0.),vec2(lattice-1));
  int row=min(int(xy.y),lattice.y-2);
  vec3 a=rowLight(row,xy.x,ray,invR,band);
  vec3 b=rowLight(row+1,xy.x,ray,invR,band);
  return mix(a,b,smoothstep(0.,1.,xy.y-float(row)));
#else
  vec3 result=vec3(0.);
  float total=0.;
  // Distant rooms have zero weight. Bound each surface to thirteen neighbours.
  int start=firstActive(P.y);
  for(int j=0;j<PROBES;j++){
    int i=start+j;
    vec3 delta=P-origin[i];
    vec3 outside=P-clamp(P,lower[i],upper[i]);
    float d2=.65+dot(delta,delta)+40.*dot(outside,outside);
    float weight=1./(d2*d2);
    if(weight<.00001)continue;
    weight*=smoothstep(.00001,.00004,weight);
    result+=probe(i,ray,invR,band)*weight;
    total+=weight;
  }
  return result/max(1.e-8,total);
#endif
}
// Trace the local reflected cone in units of one voxel. A continuous distance
// test suppresses reflections of emitters hidden behind adjacent geometry.
float openCone(vec3 ray,vec3 normal,float r){
  vec3 start=(P-gridOrigin)/voxel+normal*1.35;
  float t=1.,ao=1.;
  for(int j=0;j<STEPS;j++){
    vec3 uvw=clamp(start+ray*t,vec3(.5),gridDim-.5);
    float d=textureLod(distances,uvw/gridDim,0.).r*(255./8.);
    float coverage=smoothstep(.05,.75+r*r*t,d);
    ao=min(ao,mix(coverage,1.,smoothstep(5.,21.,t)));
    t+=max(.65,d*.85);
    if(t>21.||ao<.005)break;
  }
  return ao;
}
#if PROBES == 2 && defined(PROJECTED)
// Casa 3.4's inexpensive projected area reflections on low-F0 surfaces.
// Highly reflective finishes keep two parallax-corrected GGX samples.
vec3 directional(vec3 ray,float r,vec3 irradiance){
  int zone=areaIndex(P.y);
  vec3 sum=irradiance*vec3(.36,.29,.22);
  if(ray.x<-.001){
    vec3 w=windowPos[zone]-P;
    vec2 q=abs(w.yz-ray.yz*w.x/ray.x);
    float blur=.05+length(w)*r*r*1.65;
    vec2 win=1.-smoothstep(windowSize[zone]-blur,windowSize[zone]+blur,q);
    sum+=windowFlux[zone]*.24*win.x*win.y*smoothstep(.018,.41,irradiance.g)/ (1.+3.*r*r);
  }
  if(ray.z>.01){
    vec3 w=panelPos[zone]-P;
    vec2 q=abs(w.xy-ray.xy*w.z/ray.z);
    float blur=.08+length(w)*r*r*1.7;
    vec2 fill=1.-smoothstep(panelSize[zone]-blur,panelSize[zone]+blur,q);
    sum+=panelFlux[zone]*fill.x*fill.y/(1.+blur*blur*2.);
  }
  return sum;
}
#endif
float schlick(float f,float c){return f+(1.-f)*pow(1.-clamp(c,0.,1.),5.);}
// R8 header stores (column,row) bytes. Gutters keep bilinear taps in one page.
float diskVisibility(vec2 coord){
#if CELL == 0
  return textureLod(sunVisibility,coord,0.).r;
#else
  vec2 p=clamp(coord,0.,1.)*vec2(visibilitySize);
  ivec2 grid=visibilitySize/CELL;
  ivec2 cell=min(ivec2(p)/CELL,grid-1);
  ivec2 key=ivec2(2*cell.x,textureSize(sunVisibility,0).y-grid.y+cell.y);
  float column=round(255.*texelFetch(sunVisibility,key,0).r);
  if(column>=254.)return column-254.;
  vec2 tile=vec2(column,round(255.*texelFetch(sunVisibility,key+ivec2(1,0),0).r));
  vec2 local=p-vec2(cell*CELL);
  vec2 address=tile*float(CELL+2)+vec2(1.)+local;
  return textureLod(sunVisibility,address/vec2(textureSize(sunVisibility,0)),0.).r;
#endif
}
vec3 solar(vec3 N,vec3 V,float NoV,float r,float f0){
  float nl=dot(N,sunL);
  if(nl<=0.)return vec3(0.);
  float visible=diskVisibility(lm);
  if(visible==0.)return vec3(0.);
  vec3 H=normalize(V+sunL);
  float nh=clamp(dot(N,H),0.,1.);
  float a=max(.002,r*r+sunRadius*.5),a2=a*a;
  float q=nh*nh*(a2-1.)+1.;
  float D=a2/(PI*q*q);
  float G=.5/max(.0001,nl*sqrt(NoV*NoV*(1.-a2)+a2)+NoV*sqrt(nl*nl*(1.-a2)+a2));
  return sunEnergy*(D*G*schlick(f0,dot(V,H))*nl*visible);
}
// MATERIAL_FUNCTIONS
void main(){
  vec3 n=normalize(N+vec3(.000001)),v=normalize(eye-P);
  if(dot(n,v)<0.)n=-n;
  vec4 m=mapData[k],s=surface[k];
  // Keep fine grain through the trilinear transition without a second lookup.
  vec3 tex=texture(grain,vec3(uv.x,1.-uv.y,m.x),-.4).rgb;
  float h=dot(tex,vec3(.2126,.7152,.0722));
  // A negative transfer code denotes an sRGB colour texture.
  vec3 base=m.w<0.?mix(tex/12.92,pow((tex+.055)/1.055,vec3(2.4)),step(vec3(.04045),tex)):
            m.w>0.?pow(tex,vec3(m.w)):albedo*albedo*max(0.,h*m.y+m.z);
  vec3 dx=dFdx(P),dy=dFdy(P);
  vec3 rx=cross(dy,n),ry=cross(n,dx);
  float det=dot(dx,rx);
  vec3 slope=(rx*dFdx(h)+ry*dFdy(h))*sign(det)/max(1e-10,abs(det));
  n=normalize(n-s.z*slope);
  float band=bands[k];
  vec2 du=dFdx(uv),dv=dFdy(uv);
  vec2 maps=detailMaps[k];
  if(maps.x>=0.){
    vec2 st=vec2(uv.x,1.-uv.y),gx=du*vec2(1,-1),gy=dv*vec2(1,-1);
    vec2 rm=textureGrad(grain,vec3(st,maps.x),gx,gy).gb;
    vec3 nm=textureGrad(grain,vec3(st,maps.y),gx,gy).rgb*2.-1.;
    float handed=sign(du.x*dv.y-du.y*dv.x);
    vec3 t=dx*dv.y-dy*du.y;
    vec3 b=dy*du.x-dx*dv.x;
    if(dot(t,t)>1e-20&&dot(b,b)>1e-20)
      n=normalize(n*nm.z+handed*(normalize(t)*nm.x+normalize(b)*nm.y));
    s.x=clamp(rm.x,.08,1.);
    s.y=mix(s.y,dot(base,vec3(.2126,.7152,.0722)),rm.y);
    base*=1.-rm.y;
    band=roughBand(s.x);
  }
  vec3 lightmap=texture(light,lm).rgb;
  if(s.w>0.){pixel=vec4(displayColor(base*s.w),1.);return;}
  vec3 irradiance=exp2(lightmap*5.)-1.;
// MATERIAL_PASS
  vec3 rgb=base*irradiance;
  if(!diffuseOnly){
    float nv=clamp(dot(n,v),.001,1.);
    float r=s.x;
    // Analytic split-sum approximation for GGX (Lazarov).
    vec4 fit=r*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04);
    float a004=min(fit.x*fit.x,exp2(-9.28*nv))*fit.x+fit.y;
    vec2 ab=vec2(-1.04,1.04)*a004+fit.zw;
    float F=clamp(s.y*ab.x+ab.y,0.,1.);
    vec3 ray=reflect(-v,n);
    vec3 env=vec3(0.);
    if(!noField){
#if PROBES == 2 && defined(PROJECTED)
      if(s.y<.04)env=directional(ray,r,irradiance);
      else
#endif
      // Occluded rays see local bounce from nearby surfaces instead of black.
      {
#ifdef ADAPTIVE
        float openRay=openCone(ray,n,r);
        env=irradiance*.2;
        if(openRay>0.)env=mix(env,radiance(ray,band),openRay);
#else
        env=mix(irradiance*.2,radiance(ray,band),openCone(ray,n,r));
#endif
      }
    }
    rgb=rgb*(1.-F)+F*env+solar(n,v,nv,r,s.y);
  }
  pixel=vec4(displayColor(rgb),1.);
}
