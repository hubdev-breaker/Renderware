#version 300 es
precision highp float;
precision highp int;
precision highp sampler2DArray;
in vec3 P,N,albedo,restP,restN;
uniform bool transformed;
uniform mat3 model,normalMatrix;
in vec2 uv;
centroid in vec2 lm;
flat in int k;
uniform vec3 eye;
uniform bool diffuseOnly;
uniform highp sampler2D light,viewLut;
uniform int captureMode;
uniform sampler2DArray grain;
out vec4 pixel;

// OPTIONS
#ifdef PLANE_Z
vec3 planeFrame(vec3 q){
#ifdef WALL_Y
    return vec3(q.x,q.z,-q.y);
#else
    return q;
#endif
}
uniform int reflectionPass;
uniform vec4 viewport;
uniform sampler2D planarMap;
// The mirrored camera uses the same projection as the main pass. Store linear
// HDR in a square-root encoding so WebGL 2 needs no floating-point extensions.
float planeMix(vec3 n,float r){
    n=planeFrame(n);
    if(abs(planeFrame(P).z-PLANE_Z)>.004 || n.z<.96 || r>=.46)return 0.;
    return (1.-smoothstep(.16,.46,r))*smoothstep(.96,.999,n.z);
}
vec3 planarRadiance(vec3 env,vec3 n,float r){
    if(reflectionPass!=2)return env;
    float weight=planeMix(n,r);
    if(weight<=0.)return env;
    vec2 st=(gl_FragCoord.xy-viewport.xy)/viewport.zw;
    vec2 extent=vec2(textureSize(planarMap,0));
    float lod=log2(max(1.,r*r*min(extent.x,extent.y)*.83));
    vec3 encoded=textureLod(planarMap,st+planeFrame(n).xy*.016,lod).rgb;
    return mix(env,encoded*encoded*16.,weight);
}
#else
float planeMix(vec3 n,float r){return 0.;}
vec3 planarRadiance(vec3 env,vec3 n,float r){return env;}
#endif

#ifdef GRAIN_GAIN
// Solid detail in metres. Adjacent UV islands always query the same point.
// Limit each octave by the pixel footprint, including at grazing incidence.
float noise3D(vec3 p){
    vec3 cell=floor(p),q=fract(p);
    q=q*q*(3.-2.*q);
    vec4 v=dot(cell,vec3(1.,57.,113.))+vec4(0.,1.,57.,58.);
    vec4 a=fract(v*.1031),b=fract((v+113.)*.1031);
    a*=a+33.33;b*=b+33.33;
    vec4 h=mix(fract(a*(a+a)),fract(b*(b+b)),q.z);
    return mix(mix(h.x,h.y,q.x),mix(h.z,h.w,q.x),q.y)-.5;
}
float surfaceGrain(vec3 p,float width,float rough){
    vec3 w=p*vec3(.95,1.17,1.03);
    float fine=1.-smoothstep(.0007,.004,width);
    float mid=1.-smoothstep(.003,.016,width);
    float g=.052*noise3D(w*10.)+.125*mid*noise3D(w*94.);
    if(fine>0.)g+=fine*(.19*noise3D(w*385.)+.047*cos(1976.*w.z)*cos(1833.*(w.x+w.y)));
    return 1.+GRAIN_GAIN*g*mix(.32,1.,rough);
}
#endif
// Interpolate the view transform exported by the original Blender scene.
#ifdef RW_HYBRID
// Absolute capture (1), light delta (2), rest geometry (3), deformed geometry (4).
uniform highp sampler2D restFace;
uniform ivec2 restOffset;
uniform int deltaCount;
#endif
uniform int sourceCount;
vec3 visibleEmitters(int first,int count);
vec3 displayColor(vec3 linearRGB){
#ifdef RW_HYBRID
  if(captureMode!=0){
    // The original field is GGX-filtered offline. A stationary probe adds
    // only the radiance difference, never a second copy of the old field.
    if(captureMode==2)linearRGB+=visibleEmitters(24,deltaCount);
    else linearRGB+=visibleEmitters(72,sourceCount);
    if(captureMode==3){
      linearRGB-=visibleEmitters(24,deltaCount);
      return sqrt(clamp(linearRGB/64.,0.,1.));
    }
    if(captureMode==4){
      vec3 old=texelFetch(restFace,restOffset+ivec2(gl_FragCoord.xy),0).rgb;
      // Cancel quantisation on stationary surfaces exactly.
      vec3 now=round(sqrt(clamp(linearRGB/64.,0.,1.))*255.)/255.;
      linearRGB=(now-old)*(now+old)*64.;
    }
    if(captureMode>=2){
      // Keep byte 128 exactly neutral and spend more codes on dim changes.
      vec3 code=log2(1.+16.*min(abs(linearRGB),vec3(64.)))/log2(1025.);
      return (128.+127.*sign(linearRGB)*code)/255.;
    }
  }
#endif
  if(captureMode==1)return sqrt(clamp(linearRGB/16.,0.,1.));
#ifdef PLANE_Z
  if(reflectionPass==1){
    if(planeFrame(P).z<=PLANE_Z+.004)discard;
    if(!diffuseOnly)linearRGB+=visibleEmitters(72,sourceCount);
    return sqrt(clamp(linearRGB/16.,0.,1.));
  }
#endif
  vec3 t=47.*pow(clamp(linearRGB/16.,0.,1.),vec3(1./3.));
  vec2 xy=vec2((t.x+.5)/2304.,1.-(t.z+.5)/48.);
  vec2 a=xy+vec2(floor(t.y)/48.,0.);
  return mix(texture(viewLut,a).rgb,texture(viewLut,a+vec2(1./48.,0.)).rgb,fract(t.y));
}
#ifdef RW_HYBRID
uniform bool hasPatch,hasBounce;
uniform highp sampler3D patchField,bounceField;
uniform vec3 patchLo,patchSize;
uniform vec4 volumeInfo;
vec2 rangePair(vec3 voxelPosition){
  vec3 q=voxelPosition-patchLo;
  if(any(lessThan(q,vec3(.5)))||any(greaterThan(q,patchSize-.5)))return vec2(12.);
  return textureLod(patchField,q/patchSize,0.).rg*31.875;
}
float updatedRange(vec3 q,float d){
  if(!hasPatch)return d;
  vec2 pair=rangePair(q);
  return pair.x==pair.y?d:pair.y;
}
// Receiver correction atlas. Keep direct and indirect independent for inspection.
vec4 correction(float layer){
#ifdef LOCAL_PAGE
  vec2 coord=clamp(lm,.5/vec2(textureSize(bounceField,0).xy/2),1.-.5/vec2(textureSize(bounceField,0).xy/2))*.5;
  layer+=2.;
#else
  vec2 coord=lm;
#endif
  return textureLod(bounceField,vec3(coord,(layer+.5)*.25),0.);
}
vec3 relight(vec3 original,vec3 n,int layer){
  if(!hasBounce||captureMode==3)return original;
  vec4 indirect=correction(1.);
  if(layer!=2){
    float loss=clamp(indirect.a,0.,1.);
    original=original*(1.-loss)+correction(0.).rgb;
  }
  if(layer!=1)original+=indirect.rgb;
  return max(original,vec3(0.));
}
#else
float updatedRange(vec3 q,float d){return d;}
vec3 relight(vec3 original,vec3 n,int layer){return original;}
#endif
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
uniform bool useCaptures;
vec4 entry(int j,int c);
vec3 sampleLive(vec3 d,int id,float rough,vec3 rest);
// Parallax-corrected GGX lookup shared by all three compiled variants.
vec3 probe(int i,vec3 ray,vec3 invR,float band,float rough){
    vec3 delta=P-origin[i];
    vec3 hit=max((lower[i]-P)*invR,(upper[i]-P)*invR);
    float travel=max(0.,min(min(hit.x,hit.y),hit.z));
    vec3 dir=normalize(delta+ray*travel+1.e-6);

    vec2 coord=vec2(atan(dir.y,dir.x)*.5,asin(clamp(dir.z,-1.,1.)))/PI+.5;
    vec3 rest=sampleBand(coord,float(i),band);
    if(useCaptures&&entry(i,2).w>=0.)return sampleLive(dir,int(entry(i,2).w),rough,rest);
    return rest;
}
#if PROBES <= 4
vec3 rowLight(int row, float x,vec3 ray,vec3 invR,float band,float rough){
    int start=row*lattice.x;
#if PROBES == 2
    return probe(probeID[start+lattice.x/2],ray,invR,band,rough);
#else
    if(lattice.x==1)return probe(probeID[start],ray,invR,band,rough);
    int col=min(int(x),lattice.x-2);
    int a=probeID[start+col],b=probeID[start+col+1];
    vec3 left=probe(a,ray,invR,band,rough);
    if(a==b)return left;
    return mix(left,probe(b,ray,invR,band,rough),smoothstep(0.,1.,x-float(col)));
#endif
}
#endif
float denseWeight(int i){
    vec3 delta=P-origin[i];
    vec3 outside=P-clamp(P,lower[i],upper[i]);
    float d2=.65+dot(delta,delta)+40.*dot(outside,outside);
    float w=1./(d2*d2);
    return w*smoothstep(.00001,.00004,w);
}
vec3 radiance(vec3 ray,float band,float rough){
  vec3 invR=1./mix(min(ray,vec3(-1e-5)),max(ray,vec3(1e-5)),step(vec3(0.),ray));
#if PROBES <= 4
  // Stable world-space interpolation, with no frame-to-frame ranking.
  vec2 xy=clamp((P.xy-firstProbe)/pitch,vec2(0.),vec2(lattice-1));
  if(lattice.y==1)return rowLight(0,xy.x,ray,invR,band,rough);
  int row=min(int(xy.y),lattice.y-2);
  vec3 a=rowLight(row,xy.x,ray,invR,band,rough);
  vec3 b=rowLight(row+1,xy.x,ray,invR,band,rough);
  return mix(a,b,smoothstep(0.,1.,xy.y-float(row)));
#else
  vec3 result=vec3(0.);
  float total=0.;
  // Distant probes have zero weight. Bound each surface to thirteen neighbours.
  int start=firstActive(P.y);
  for(int j=0;j<PROBES;j++){
    int i=start+j;
    float weight=denseWeight(i);
    if(weight<=0.)continue;
    result+=probe(i,ray,invR,band,rough)*weight;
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
    float d=updatedRange(uvw,textureLod(distances,uvw/gridDim,0.).r*(255./8.));
    float coverage=smoothstep(.05,.75+r*r*t,d);
    // Distance samples within a voxel can include the reflector itself.
    float confidence=smoothstep(.5,2.8,t)*(1.-smoothstep(5.,21.,t));
    ao=min(ao,mix(1.,coverage,confidence));
    t+=max(.65,d*.85);
    if(t>21.||ao<.005)break;
  }
  return ao;
}
// R8 header stores (column,row) bytes. Gutters keep bilinear taps in one page.
float bakedDisk(vec2 coord){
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
float diskVisibility(vec2 coord){
  float v=bakedDisk(coord);
#ifdef RW_HYBRID
  if(hasPatch&&hasBounce)v=clamp(v+correction(0.).a,0.,1.);
#endif
  return v;
}
vec3 solar(vec3 N,vec3 V,float NoV,float r,vec3 f0){
  float nl=dot(N,sunL);
  if(!any(greaterThan(sunEnergy,vec3(0.)))||nl<=0.)return vec3(0.);
  float visible=diskVisibility(lm);
  if(visible==0.)return vec3(0.);
  vec3 H=normalize(V+sunL);
  float nh=clamp(dot(N,H),0.,1.);
  float a=max(.002,r*r+sunRadius*.5),a2=a*a;
  float q=nh*nh*(a2-1.)+1.;
  float D=a2/(PI*q*q);
  float G=.5/max(.0001,nl*sqrt(NoV*NoV*(1.-a2)+a2)+NoV*sqrt(nl*nl*(1.-a2)+a2));
  return sunEnergy*(D*G*mix(f0,vec3(1.),pow(1.-clamp(dot(V,H),0.,1.),5.))*nl*visible);
}
#define VOLUME_TRACE
const float blockedField=.14;
// VISOR
vec2 integratedGGX(float r,float nv){
    // Analytic split-sum approximation for GGX (Lazarov).
    vec4 fit=r*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04);
    float a004=min(fit.x*fit.x,exp2(-9.28*nv))*fit.x+fit.y;
    vec2 ab=vec2(-1.04,1.04)*a004+fit.zw;
    return ab;
}
// Account for the energy returned by repeated microfacet scattering.
// The single-scatter white furnace response is A+B.
vec3 conductorEnergy(vec3 f,vec2 ab){
    vec3 single=clamp(f*ab.x+ab.y,0.,1.);
    vec3 average=f+(1.-f)/21.;
    float lost=clamp(1.-ab.x-ab.y,0.,.95);
    return min(vec3(1.),single/(1.-average*lost));
}
// A diffuse bake already carries the source material response. Only
// the additional grazing loss is applied here. High F0 can also represent
// mixed conductors, where the unbaked diffuse fraction must be preserved.
float diffuseWeight(float F,float f0){
    return (1.-F)/max(1.-F,1.-min(.08,f0));
}
vec3 incidentLight(vec3 ray,vec3 n,float band,float r,vec3 irradiance){
    if(noField)return vec3(0.);
#ifdef PLANE_Z
    if(reflectionPass==2&&planeMix(n,r)>=1.)return planarRadiance(vec3(0.),n,r);
#endif
    float visibility=openCone(ray,n,r);
    // A blocked lobe still receives light from the blocker. Use the
    // broad field for this low-frequency component, with one probe lookup.
    float spread=(1.-visibility)*(1.-r);
    float lobe=mix(r,1.,spread);
    float wide=band+floor((levels-1.-band)*spread+.5);
    vec3 bounced=fieldSample(ray,wide,lobe);
    vec3 env=mix(irradiance*.36+bounced*blockedField,bounced,visibility);
    return planarRadiance(env,n,r);
}
// SURFACE_DETAIL
// MATERIAL_FUNCTIONS
void main(){
  vec3 n=normalize(N+vec3(.000001)),v=normalize(eye-P);
  if(dot(n,v)<0.)n=-n;
  // Pixel footprint of geometric curvature. Widen only undersampled highlights.
  vec3 gxN=dFdx(n),gyN=dFdy(n);
  float specVariance=min(.024,.14*(dot(gxN,gxN)+dot(gyN,gyN)));
  if(scan==7){
    vec3 energy=relight(illumination(lm),n,0);
    if(editCount>0)energy=max(vec3(0.),energy+changes(n));
    pixel=vec4(displayColor(.56*energy),1.);return;
  }
  vec4 m=mapData[k],s=surface[k];
  vec3 dx=dFdx(P),dy=dFdy(P);
  vec3 sx=dFdx(restP),sy=dFdy(restP);
  // Keep fine grain through the trilinear transition without a second lookup.
  vec3 tex=texture(grain,vec3(uv.x,1.-uv.y,m.x),-.4).rgb;
#ifdef TRI_SCALE
  float scale=spatialScale[k];
  if(scale>0.)tex=solidTexture(restP*scale+vec3(.27,.49,.71),restN,m.x,sx*scale,sy*scale);
#endif
  float h=dot(tex,vec3(.2126,.7152,.0722));
  // A negative transfer code denotes an sRGB colour texture.
  vec3 base=m.w<0.?mix(tex/12.92,pow((tex+.055)/1.055,vec3(2.4)),step(vec3(.04045),tex)):
            m.w>0.?pow(tex,vec3(m.w)):albedo*albedo*max(0.,h*m.y+m.z);

#ifdef GRAIN_GAIN
#ifdef MICRO_SURFACE
  if(micro[k].y==0.)
#endif
  base*=surfaceGrain(restP,max(length(sx),length(sy)),s.x);
#endif
  vec3 rx=cross(dy,n),ry=cross(n,dx);
  float det=dot(dx,rx);
  vec3 slope=(rx*dFdx(h)+ry*dFdy(h))*sign(det)/max(1e-10,abs(det));
  n=normalize(n-s.z*slope);
#ifdef MICRO_SURFACE
  vec4 props=micro[k];
  float footprint=max(length(sx),length(sy));
  float relief=0.;
  if(any(notEqual(props,vec4(0.))))relief=microHeight(restP,footprint,props.x);
  vec3 grad=(rx*dFdx(relief)+ry*dFdy(relief))*sign(det)/max(1e-10,abs(det));
  base*=max(.35,1.+.53*props.y*relief);
  n=normalize(n-.00085*props.z*grad);
  s.x=clamp(s.x-.24*props.z*relief,.02,1.);
#endif
  float band=bands[k];
  vec2 du=dFdx(uv),dv=dFdy(uv);
  vec2 maps=detailMaps[k];
  vec3 specColor=vec3(s.y);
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
    // Preserve wavelength-dependent F0 on packed metallic surfaces.
    specColor=mix(specColor,base,rm.y);
    base*=1.-rm.y;
    band=roughBand(s.x);
  }
  // FINISH_MAP
  if(specVariance>.00002&&s.x<.6&&scan!=3){
    float a=s.x*s.x;
    s.x=sqrt(sqrt(a*a+specVariance*(1.-smoothstep(.42,.6,s.x))));
    band=roughBand(s.x);
  }
  if(s.w>0. && scan<=0){pixel=vec4(displayColor(captureMode==2?vec3(0.):base*emissionTint[k]*s.w),1.);return;}
  vec3 irradiance=((scan>=1&&scan<=3)||scan==8)?vec3(0.):illumination(lm);
  if(scan<=0||scan>=4&&scan!=8){
    vec3 rest=irradiance;
    irradiance=relight(rest,n,scan==4?1:scan==5?2:0);
    if(captureMode==2)irradiance-=rest;
  }
  if(editCount>0 && (scan<=0||scan==4||scan==6))irradiance=max(vec3(0.),irradiance+changes(n));
// MATERIAL_PASS
  if(inspect(base,n,s.x,irradiance))return;
  vec3 rgb=base*irradiance;
  if(!diffuseOnly){
    float nv=clamp(dot(n,v),.001,1.);
    float r=s.x;
    vec2 ab=integratedGGX(r,nv);
    float F=clamp(s.y*ab.x+ab.y,0.,1.);
    vec3 ray=reflect(-v,n);
    vec3 env=F>0.?incidentLight(ray,n,band,r,irradiance):vec3(0.);
    vec3 response=maps.x>=0.?conductorEnergy(specColor,ab):vec3(F);
    rgb=rgb*diffuseWeight(F,s.y)+response*env+solar(n,v,nv,r,specColor);
  }
  pixel=vec4(displayColor(rgb),1.);
}
