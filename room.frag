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
const float gain[10]=float[](1.36,2.12,2.15,2.37,2.18,.65,1.,1.,1.4,4.15);
const float rough[10]=float[](.81,.387,.31,.325,.83,.206,.55,.96,.56,.39);
const float spec[10]=float[](.12,.33,.42,.53,.1,.9,.15,0.,.25,.42);
const float bump[10]=float[](.002,.0017,.0042,.003,.004,.001,0.,0.,.001,.004);
void main(){
  vec3 n=normalize(N+vec3(.000001)),v=normalize(eye-P);
  if(dot(n,v)<0.)n=-n;
  vec3 tex=texture(grain,vec3(uv.x,1.-uv.y,float(k<5?k:(k==6?5:k==7?6:0)))).rgb;
  if(k==7){pixel=vec4(displayColor(pow(tex,vec3(2.13))*4.2),1.);return;}
  float height=dot(tex,vec3(.2126,.7152,.0722));
  float mid=k==1?.257:k==3?.418:.502;
  vec3 base=k==6?pow(tex,vec3(2.12)):albedo*albedo*max(.0,1.+(height-mid)*gain[k]);
  vec3 m=texture(light,lm).rgb;
  vec3 irr=exp2(m*5.)-1.;
  vec3 rgb=base*irr;
  // Surface gradient from the same height map used by Blender.
  vec3 dx=dFdx(P),dy=dFdy(P);
  vec3 rx=cross(dy,n),ry=cross(n,dx);
  float det=dot(dx,rx);
  vec3 slope=(rx*dFdx(height)+ry*dFdy(height))*sign(det)/max(1e-10,abs(det));
  if(k!=6)n=normalize(n-.36*bump[k]*slope);
  // Directional residual. Window and sun glints remain camera-dependent.
  vec3 w=(P.y<7.55?vec3(-1.57,5.465,1.73):vec3(-3.03,12.535,1.73))-P;
  vec3 refl=reflect(-v,n);
  float r=rough[k],dist=length(w);
  float fresnel=(k==5?.24:.08)*spec[k]+.38*pow(1.-clamp(dot(n,v),0.,1.),5.);
  float gloss=clamp(1.+(tex.r-.5)*1.55,.55,1.45);
  vec3 reflected=irr*.36;
  if(refl.x<-.001){
    vec2 delta=w.yz-refl.yz*w.x/refl.x;
    float softness=.05+r*r*dist*1.65;
    vec2 win=1.-smoothstep(vec2(1.04,.78)-softness,vec2(1.04,.78)+softness,abs(delta));
    float shade=smoothstep(.018,.41,irr.g);
    reflected+=shade*win.x*win.y*vec3(1.8,1.9,2.)/(1.+3.*r*r);
  }
  // Ceiling softboxes reflected in the turned brass and waxed wood.
  vec3 fillD=vec3(0.,P.y<7.55?3.865:10.935,2.63)-P;
  if(refl.z>.01){
    vec2 q=abs(fillD.xy-refl.xy*fillD.z/refl.z);
    vec2 boxHalf=vec2(1.,2.);
    float blur=.08+length(fillD)*r*r*1.7;
    vec2 coverage=1.-smoothstep(boxHalf-blur,boxHalf+blur,q);
    reflected+=coverage.x*coverage.y*vec3(2.25,1.89,1.6)/(1.+blur*blur*2.);
  }
  if(k==5){
    // Reflected footprint of the fill above the doorway.
    vec3 aperture=vec3(.06,7.84,1.98)-P;
    float d2=dot(aperture,aperture);
    float energy=pow(max(dot(refl,normalize(aperture)),0.),3.+5.*d2);
    reflected+=vec3(5.8,5.,4.2)*energy/(.52+.26*d2);
  }
  vec3 sun=normalize(vec3(-1.,.464,.552));
  float alpha=max(.04,r*r),h=clamp(dot(n,normalize(v+sun)),0.,1.);
  float d=1.+h*h*(alpha*alpha-1.);
  reflected+=vec3(1.,.705,.414)*smoothstep(1.08,2.8,irr.r)*alpha*alpha/max(.001,d*d);
  vec3 shine=mix(vec3(1.),vec3(1.,.904,.79),k==5?.88:0.);
  if(!diffuseOnly){
    // Mix the glossy lobe with diffuse transmission, especially on grazing stone.
    vec3 highlights=fresnel*gloss*reflected*shine;
    if(k==2){
      float fill=smoothstep(.22,.72,irr.g);
      // A nearby aperture subtends a wider solid angle than a distant one.
      float alignment=max(0.,dot(refl,normalize(w)));
      float spread=pow(alignment,12.)/(1.+dist*dist*.5);
      highlights+=spread*vec3(.47,.475,.48)*smoothstep(.08,.28,irr.g);
      rgb*=1.-fill*min(.12,.055+fresnel);
      highlights*=mix(1.,.38,fill);
    }
    if(k==1||k==6){
      // Broad warm reflection from the plaster opposite varnished surfaces.
      highlights+=vec3(.0057,.00425,.0028)*smoothstep(.004,.25,irr.r);
    }
    if(k==8){
      // Thin leaves are viewed from both sides but have a single lightmap sample.
      rgb=max(rgb,base*vec3(.22,.19,.164));
    }
    // The mortar gap is narrower than a texel. Its atlas samples fall
    // beneath opaque flags, so bound its ambient term at the recessed joint.
    if((k==0 && P.z<-.002) || (k==2 && P.z<.002 && abs(N.z)<.997)){
      rgb=max(rgb,vec3(.078,.054,.038)*(.8+.4*height));
    }
    // The recessed leather seat is sheltered by the back and rolled arms.
    if(k==3)highlights*=.31+.69*smoothstep(.50,.63,P.z);
    if(k==5)rgb*=vec3(.69,.76,.86);
    rgb+=highlights;
  }
  pixel=vec4(displayColor(rgb),1.);
}
