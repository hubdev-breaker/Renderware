#version 300 es
precision highp float;
uniform vec2 resolution;
uniform vec3 color,radius,absorption;
uniform float ior,rough,metal,anisotropy,rotation,coat,coatRough,coatIOR,transmission,subsurface,azimuth;
out vec4 pixel;
const float PI=3.14159265359;
// SURFACE
const vec3 sky=vec3(.28,.32,.39);
const vec3 center=vec3(0.,0.,.5);
const float R=.5,sourceAngle=.085,power=4.5;
vec3 L;
vec3 grid(vec3 p,float footprint){
    vec2 q=p.xy*3.;
    // Integral of the two-period square wave across the projected footprint.
    float w=max(.0001,footprint*3.);
    vec2 signCell=(abs(mod(q-w*.5,2.)-1.)-abs(mod(q+w*.5,2.)-1.))/w;
    vec3 mid=vec3(.225,.2025,.1725),contrast=vec3(.155,.1175,.0725);
    return mid-signCell.x*signCell.y*contrast;
}
vec3 world(vec3 o,vec3 ray,float blur){
    if(ray.z>=-.00001)return sky;
    float d=-o.z/ray.z;
    vec3 p=o+ray*d;
    float r=max(.0001,blur*d/max(.05,-ray.z));
    vec3 toBall=center-p;
    float z=dot(toBall,L);
    float penumbra=max(.0001,z*tan(sourceAngle));
    float visibility=z<=0.?1.:smoothstep(-penumbra,penumbra,length(toBall-z*L)-R);
    float ao=1.-min(1.,R*R*R/pow(length(toBall),3.));
    return grid(p,r)*(sky*ao+vec3(visibility*L.z*power/PI));
}
vec3 through(vec3 p,vec3 n,vec3 v){
    vec3 ray=refract(-v,n,1./ior),sum=vec3(0),weight=vec3(1);
    for(int j=0;j<3;j++){
        float d=max(0.,-2.*dot(p-center,ray));
        p+=ray*d;
        vec3 inward=normalize(center-p);
        vec3 outDir=refract(ray,inward,ior);
        weight*=beer(absorption,d);
        float fres=dielectric(-dot(ray,inward),1./ior);
        if(dot(outDir,outDir)>0.)sum+=weight*(1.-fres)*world(p,outDir,rough*rough);
        weight*=fres;
        ray=reflect(ray,inward);
    }
    return sum;
}
vec3 shade(vec3 p,vec3 n,vec3 v){
    vec3 t=normalize(vec3(-n.y,n.x,0.)+vec3(1.e-7,0,0));
    t=cos(rotation*2.*PI)*t+sin(rotation*2.*PI)*cross(n,t);
    vec3 b=cross(n,t),ray=reflect(-v,n);
    float nv=max(0.,dot(n,v)),nl=dot(n,L),vh=dot(v,normalize(v+L));
    vec3 f=mix(vec3(f0(ior)),color,metal);
    vec3 directF=mix(f,vec3(1),pow(1.-clamp(vh,0.,1.),5.));
    float fr=dielectric(nv,ior);
    vec3 envF=mix(vec3(fr),mix(color,vec3(1),pow(1.-nv,5.)),metal);
    vec3 refl=envF*world(p,ray,rough*rough)+directF*power*lobe(n,t,b,v,L,rough,anisotropy,sourceAngle);
    vec3 cosine=vec3(max(nl,0.));
    if(subsurface>0.)cosine=mix(cosine,diffuseProfile(nl,radius,1./R),subsurface);
    vec3 skyI=sky*(.5+.5*n.z);
    vec3 floorI=vec3(.225,.2025,.1725)*(sky+power*L.z/PI)*(.5-.5*n.z)*(1.-sq(R/(p.z+R)));
    vec3 base=color*(skyI+floorI+cosine*(power/PI));
    if(transmission>0.)base=mix(base,color*through(p,n,v),transmission);
    vec3 result=refl+base*(1.-metal)*(1.-fr);
    if(coat>0.){
        float outer=dielectric(nv,coatIOR);
        float c=dielectric(vh,coatIOR);
        vec3 top=outer*world(p,ray,coatRough*coatRough)+power*c*lobe(n,t,b,v,L,coatRough,0.,sourceAngle);
        result=result*(1.-coat*outer)+coat*top;
    }
    return result;
}
void main(){
    vec2 uv=(gl_FragCoord.xy-.5*resolution)/resolution.x;
    vec3 eye=vec3(0,-2.95,1.32),f=normalize(vec3(0,0,.51)-eye);
    L=normalize(vec3(-.55,-.52,.72));
    L.xy=mat2(cos(azimuth),sin(azimuth),-sin(azimuth),cos(azimuth))*L.xy;
    vec3 d=normalize(f*55./36.+vec3(uv.x,0,0)+cross(vec3(1,0,0),f)*uv.y);
    vec3 q=eye-center;
    float h=dot(q,d),k=h*h-dot(q,q)+R*R;
    vec3 rgb;
    if(k<0.)rgb=world(eye,d,36./(55.*resolution.x));
    else{
        vec3 p=eye-d*(h+sqrt(k));
        rgb=shade(p,normalize(p-center),-d);
    }
    rgb=max(vec3(0.),rgb);
    pixel=vec4(mix(12.92*rgb,1.055*pow(rgb,vec3(1./2.4))-.055,step(vec3(.0031308),rgb)),1.);
}
