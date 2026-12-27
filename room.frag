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
const float gain[10]=float[](1.25,2.9,2.4,3.2,2.2,.65,1.,1.,1.4,2.8);
const float rough[10]=float[](.86,.42,.47,.37,.81,.235,.49,.96,.59,.29);
const float spec[10]=float[](.12,.32,.27,.46,.1,.9,.19,0.,.25,.51);
void main(){
  vec3 n=normalize(N+vec3(.000001)),v=normalize(eye-P);
  if(dot(n,v)<0.)n=-n;
  vec3 tex=texture(grain,vec3(uv.x,1.-uv.y,float(k<5?k:(k==6?5:k==7?6:0)))).rgb;
  if(k==7){pixel=vec4(displayColor(tex*4.3),1.);return;}
  vec3 base=k==6?pow(tex,vec3(1.8)):albedo*albedo*max(.002,1.+(tex.r-.502)*gain[k]);
  vec3 m=texture(light,lm).rgb;
  vec3 irr=exp2(m*5.)-1.;
  vec3 rgb=base*irr;
  // Surface gradient from the same height map used by Blender.
  vec3 dx=dFdx(P),dy=dFdy(P);
  vec3 rx=cross(dy,n),ry=cross(n,dx);
  float det=dot(dx,rx);
  vec3 slope=(rx*dFdx(tex.r)+ry*dFdy(tex.r))*sign(det)/max(1e-10,abs(det));
  if(k!=6)n=normalize(n-.00048*slope);
  // Directional residual. Window and sun glints remain camera-dependent.
  vec3 w=(P.y<7.55?vec3(-1.43,5.235,1.73):vec3(-2.86,12.455,1.73))-P;
  vec3 refl=reflect(-v,n);
  float r=rough[k],dist=length(w);
  float fresnel=.08*spec[k]+.38*pow(1.-clamp(dot(n,v),0.,1.),5.);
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
  vec3 fillD=vec3(0.,P.y<7.55?3.635:10.855,2.63)-P;
  if(refl.z>.01){
    vec2 q=abs(fillD.xy-refl.xy*fillD.z/refl.z);
    vec2 boxHalf=vec2(P.y<7.55?1.:2.,2.);
    float blur=.08+length(fillD)*r*r*1.7;
    vec2 coverage=1.-smoothstep(boxHalf-blur,boxHalf+blur,q);
    reflected+=coverage.x*coverage.y*vec3(2.25,1.89,1.6)/(1.+blur*blur*2.);
  }
  if(k==5){
    float env=pow(max(dot(refl,normalize(vec3(.58,.39,.71))),0.),18.);
    reflected+=vec3(2.1,1.85,1.6)*env;
  }
  vec3 sun=normalize(vec3(-1.,.49,.512));
  float alpha=max(.04,r*r),h=clamp(dot(n,normalize(v+sun)),0.,1.);
  float d=1.+h*h*(alpha*alpha-1.);
  reflected+=vec3(1.,.729,.447)*smoothstep(1.08,2.8,irr.r)*alpha*alpha/max(.001,d*d);
  vec3 shine=mix(vec3(1.),vec3(1.,.63,.27),k==5?.88:0.);
  if(!diffuseOnly)rgb+=fresnel*gloss*reflected*shine;
  pixel=vec4(displayColor(rgb),1.);
}
