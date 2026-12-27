#version 300 es
precision highp float;
precision highp int;
precision highp sampler2DArray;
in vec3 P,N,albedo;
in vec2 uv,lm;
flat in int k;
uniform vec3 eye;
uniform sampler2D light;
uniform sampler2DArray grain;
out vec4 pixel;
float sq(float f){return f*f;}
void main(){
  vec3 n=normalize(N+vec3(.00001));
  vec3 v=normalize(eye-P);
  if(k==8&&dot(n,v)<0.) n=-n;
  vec3 m=texture(light,lm).rgb;
  vec2 t=uv;
  if(k==0)t=P.xy*abs(n.z)+P.xz*abs(n.y)+P.yz*abs(n.x);
  if(k==4)t*=2.6;
  if(k==1)t*=vec2(.81,1.54);
  if(k==3||k==9)t*=2.38;
  if(k==2)t*=1.43;
  if(k==7){
    vec2 uvGarden=(P.yz-(P.y<7.55?vec2(5.235,1.73):vec2(12.455,1.73)))-2.2*v.yz/max(v.x,.12);
    t=vec2(.5,.48)+vec2(.153,-.178)*uvGarden;
  }
  if(k==3)t=P.xy*2.1;
  vec3 tex=texture(grain,vec3(t,k>4?(k==6?5.:(k==7?6.:0.)):float(k))).rgb;
  if(k==7){pixel=vec4(min(vec3(1.),tex*1.43+vec3(.21,.191,.146)),1);return;}
  float noise=tex.r-.502;
  if(k==0)noise*=.43;
  if(k==3){
    vec3 weight=pow(abs(n),vec3(5.));
    weight/=max(.0001,weight.x+weight.y+weight.z);
    noise=dot(weight,vec3(texture(grain,vec3(P.yz*2.1,3.)).r,
                          texture(grain,vec3(P.xz*2.1,3.)).r,tex.r))-.502;
  }
  if(k==2||k==3||k==1){
    vec2 st=(k==1?uv*vec2(2.2,4.5):t*2.03);
    vec3 micro=texture(grain,vec3(st,float(k))).rgb-.502;
    noise+=k==3?.12*micro.r:.7*micro.r;
    n=normalize(n+(micro.r*vec3(.81,.41,.32)+noise*vec3(-.52,.67,-.36))*.72);
  }
  vec3 color=k==6?tex*1.32:albedo*(1.+noise*(k==1?1.16:1.38));
  vec3 sun=normalize(vec3(-1.,.342,.549));
  vec3 windowPos=P.y<7.55?vec3(-1.35,5.235,1.73):vec3(-2.81,12.455,1.73);
  vec3 D=windowPos-P;
  float sky=2.2*sq(m.r);
  float ao=m.b;
  if(k==2)ao=max(ao,.73);
  if(k==3){
    float patina=1.-smoothstep(.51,.96,max(max(abs(N.x),abs(N.y)),abs(N.z)));
    color*=vec3(.91,.95,1.)*(.97+patina*.56+noise*.64);
  }
  if(k==1)color*=vec3(.89,.925,.97);
  if(P.z<.014 && k==0)ao=max(ao,.64);
  if(P.z<.024&&k!=1){
    vec2 dChair=(P.xy-vec2(-1.56,11.685))/.585;
    ao*=1.-.76*exp(-1.34*dot(dChair,dChair));
    vec2 dCase=(P.xy-vec2(-.046,14.036))/vec2(1.,.36);
    ao*=1.-.56*exp(-sq(sq(dCase.x))-sq(dCase.y));
  }
  float fill=.078+.64/(1.+dot(D,D)*.25)+.088*smoothstep(0.,1.7,P.z);
  float bounce=.33/(1.+sq(D.y-1.)*.42+sq(D.x+2.5)*.43+sq(P.z)*.41);
  vec3 irradiance=(vec3(1.,.832,.667)*(fill+bounce))*(.092+.908*pow(ao,1.62));
  irradiance+=vec3(1.,.99,1.04)*sky*1.42;
  irradiance+=max(0.,dot(n,sun))*m.g*vec3(7.3,4.83,2.61);
  vec3 refl=reflect(-v,n);
  if(k==4){
    vec2 a=abs(P.xy-vec2(-1.525,11.27));
    float hem=min(.965-a.x,.86-a.y);
    color*=.87+.13*cos(P.x*620.)*sin(P.y*602.);
    if(hem<.027)color*=.76;
  }
  if(k==9)color*=.91+.12*sin(P.z*277.+noise*4.);
  float shine=k==5?.53:(k==3?.18:(k==1?.038:(k==2?.049:(k==9?.077:.003))));
  float gloss=clamp(1.+noise*4.,.18,2.);
  vec3 H=normalize(v+normalize(D));
  float spec=pow(max(0.,dot(n,H)),k==5?88.:22.)*sky*2.5;
  if(refl.x<-.01){
    vec3 s=D-refl*D.x/refl.x;
    float soft=.19+length(D)*.07;
    vec2 inside=1.-smoothstep(vec2(1.07,.83)-soft,vec2(1.07,.83)+soft,abs(s.yz));
    spec+=inside.x*inside.y*(k==5?3.:(k==2?.53:.76))*ao;
    if(k==2||k==1)spec+=.18*exp(-.18*dot(s.yz,s.yz))*ao;
  }
  spec+=m.g*(.22+pow(max(dot(refl,sun),0.),16.)*3.);
  vec3 radiance=color*color*irradiance+shine*gloss*(spec+.039*ao)*(k==5?vec3(1.,.62,.21):vec3(1.));
  // Filmic highlight roll-off, output in display space.
  if(k==5)radiance+=vec3(.17,.093,.023)*pow(1.-abs(dot(n,v)),2.)*ao;
  vec3 col=sqrt(radiance*1.29/(1.+radiance*1.07));
  pixel=vec4(pow(col,vec3(1.1)),1);
}
