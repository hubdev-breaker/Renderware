// One local program for every profile. All distances are metres.
uniform int component;
uniform highp sampler2D localMap;
vec3 layer(vec2 st,float slice){
    return textureLod(localMap,vec2(st.x,(st.y+slice)/3.),0.).rgb;
}
uniform bool noField;
vec3 decode(vec3 c){return (exp2(c*(255./32.))-1.)/32.;}
vec3 level(vec2 st,float index){
    vec2 size=vec2(256.,128.);
    vec2 origin=vec2(mod(index-1.,2.),floor((index-1.)*.5)+4.)*size;
    if(index<.5){size=vec2(1024.,512.);origin=vec2(0.);}
    vec2 coord=clamp(st*size,vec2(.5),size-.5);
    return decode(layer((origin+coord)/1024.,2.));
}
vec3 sky(vec3 d,float r){
    if(noField)return vec3(0);
    float lod=clamp(10.*r,0.,8.);
    vec2 st=vec2(.5+atan(d.x,d.y)/(2.*PI),.5+asin(clamp(d.z,-1.,1.))/PI);
    return mix(level(st,floor(lod)),level(st,ceil(lod)),fract(lod));
}
vec3 exitNormal(vec2 ab){
    vec2 v=ab*2.-1.;
    vec3 n=vec3(v,1.-abs(v.x)-abs(v.y));
    n.xy-=sign(n.xy)*max(-n.z,0.);
    return normalize(n);
}
// VISOR
void main(){
    vec3 v=normalize(eye-P),n=normalize(N);
    if(dot(n,v)<0.)n=-n;
    vec3 direct=decode(layer(lm,0.));
    vec3 indirect=decode(layer(lm,1.));
    vec3 lightIn=component==1?direct:component==2?indirect:direct+indirect;
    vec3 rest=lightIn;
    lightIn=relight(rest,n,component);
    if(captureMode==2)lightIn-=rest;
    if(scan==7){
        if(editCount>0)lightIn=max(vec3(0.),lightIn+changes(n));
        pixel=vec4(displayColor(.56*lightIn),1.);return;
    }
    vec4 data=textureInfo[k],top=finish[k],absorb=volume[k];
    vec3 base=paint[k].xyz;
    float metal=paint[k].a;
    vec3 dx=dFdx(P),dy=dFdy(P);
    vec2 du=dFdx(uv),dv=dFdy(uv);
    float nv=clamp(dot(n,v),0.,1.);
    vec3 ray=reflect(-v,n);
    float f=dielectric(nv,top.y);
    if(data.x>=0.){
        float h=dot(texture(grain,vec3(uv.x,1.-uv.y,data.x),-.4).rgb,vec3(.2126,.7152,.0722));
        base=albedo*albedo*max(0.,h*data.y+data.z);
        f=data.w+(1.-data.w)*pow(1.-nv,5.);
    }
    // Blender's diffuse transport already includes its subsurface paths.
    if(editCount>0 && component!=2)lightIn=max(vec3(0.),lightIn+changes(n));
    if(inspect(base,n,top.x,lightIn))return;
    vec3 diffuse=lightIn*base;
    if(diffuseOnly){
        if(captureMode!=0)diffuse*=(1.-metal)*(1.-absorb.w);
        pixel=vec4(displayColor(diffuse),1);return;
    }
    vec3 reflection=sky(ray,top.x);
    if(axis[k].x>0.){
        vec3 t=dx*dv.y-dy*du.y;
        t-=dot(t,n)*n;
        if(dot(t,t)<1.e-18)t=cross(n,abs(n.z)>.95?vec3(1,0,0):vec3(0,0,1));
        t=normalize(t);
        t=t*cos(2.*PI*axis[k].y)+cross(n,t)*sin(2.*PI*axis[k].y);
        float a=sqrt(max(.1,1.-.9*axis[k].x));
        vec3 spread=t*top.x*top.x*(1./a-a);
        float r=top.x*sqrt(a);
        reflection=.5*sky(ray,r)+.25*(sky(normalize(ray+spread),r)+sky(normalize(ray-spread),r));
    }
    if(absorb.w>0.){
        vec3 exitData=layer(vec2(lm.x+thicknessOffset,.5+.5*lm.y),2.);
        vec3 inward=refract(-v,n,1./top.y);
        vec3 outN=exitNormal(exitData.gb);
        float thickness=.2*exitData.r*exitData.r;
        if(transformed){
            outN=normalize(normalMatrix*outN);
            thickness/=max(1.e-6,length(transpose(normalMatrix)*inward));
        }
        float path=thickness/max(.05,-dot(inward,n));
        vec3 escaped=refract(inward,-outN,top.y);
        float exitF=dielectric(max(0.,dot(inward,outN)),1./top.y);
        vec3 through=dot(escaped,escaped)>.01?sky(escaped,sqrt(2.)*top.x):vec3(0.);
        vec3 internal=sky(reflect(inward,outN),top.x)*beer(absorb.xyz,path);
        vec3 transmitted=mix(through,internal,exitF)*beer(absorb.xyz,path);
        diffuse=mix(diffuse,base*transmitted,absorb.w);
    }
    vec3 conductor=mix(base,vec3(1),pow(1.-nv,5.));
    vec3 rgb=diffuse*(1.-metal)*(1.-f)+reflection*mix(vec3(f),conductor,metal);
    if(top.z>0.)rgb=mix(rgb,sky(ray,top.w),top.z*dielectric(nv,1.5));
    pixel=vec4(displayColor(rgb),1.);
}
