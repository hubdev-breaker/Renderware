// Optional branch compiled only for constant Principled materials.
// Local diffuse transport is the same field used by the rest of the scene.
vec3 meshSurface(vec3 modulation,vec3 n,vec3 v,vec3 irradiance,vec3 dx,vec3 dy,vec2 du,vec2 dv,float curvature,float r,float band){
    vec4 props=optics[k],top=finish[k],scatter=medium[k],volume=attenuation[k];
    vec3 base=pigment[k].rgb*modulation;
    float metal=pigment[k].a;
    // Probe passes collect the diffuse return. Do not count the same
    // reflected/transmitted energy again as Lambertian illumination.
    if(diffuseOnly)return base*irradiance*(captureMode==0?1.:(1.-metal)*(1.-props.y));
    vec3 t=dx*dv.y-dy*du.y;
    t-=dot(n,t)*n;
    if(dot(t,t)<1.e-18)t=cross(abs(n.z)<.95?vec3(0,0,1):vec3(1,0,0),n);
    t=normalize(t);
    t=t*cos(props.w*2.*PI)+cross(n,t)*sin(props.w*2.*PI);
    vec3 b=cross(n,t),ray=reflect(-v,n);
    float nv=clamp(dot(n,v),0.,1.),nl=dot(n,sunL);
    float vh=clamp(dot(v,normalize(v+sunL)),0.,1.);
    vec3 sun=any(greaterThan(sunEnergy,vec3(0.)))?sunEnergy*diskVisibility(lm):vec3(0.);
    vec3 refracted=refract(-v,n,1./props.x);
    vec2 weight=integratedGGX(r,nv);
    float fr=clamp(f0(props.x)*weight.x+weight.y,0.,1.);
    vec3 envF=mix(vec3(fr),conductorEnergy(base,weight),metal);
    vec3 df=mix(vec3(dielectric(vh,props.x)),mix(base,vec3(1),pow(1.-vh,5.)),metal);
    vec3 reflected=incidentLight(ray,n,band,r,irradiance);
    vec3 diffuse=irradiance;
    if(scatter.w>0.){
        // Diffuse broadening estimated from the derivative of the normal field.
        vec3 response=diffuseProfile(nl,scatter.xyz,curvature);
        diffuse=max(vec3(0),diffuse+scatter.w*sun*(response-max(0.,nl))/PI);
    }
    vec3 underlying=base*diffuse;
    if(props.y>0.&&dot(refracted,refracted)>0.){
        float path=volume.w/max(.01,-dot(refracted,n));
        vec3 incident=fieldSample(refracted,bands[k],r)*beer(volume.xyz,path);
        underlying=mix(underlying,base*incident,props.y);
    }
    vec3 rgb=underlying*(1.-metal)*diffuseWeight(fr,f0(props.x))+reflected*envF+
             sun*df*lobe(n,t,b,v,sunL,r,props.z,sunRadius);
#ifdef MICRO_SURFACE
    float fuzz=micro[k].w*pow(1.-nv,3.);
    rgb=mix(rgb,sqrt(base)*irradiance*1.55,fuzz);
#endif
    if(top.x>0.){
        vec2 coatWeight=integratedGGX(top.y,nv);
        float f=clamp(f0(top.z)*coatWeight.x+coatWeight.y,0.,1.);
        vec3 coat=(noField?vec3(0.):f*planarRadiance(fieldSample(ray,roughBand(top.y),top.y),n,top.y))+sun*dielectric(vh,top.z)*lobe(n,t,b,v,sunL,top.y,0.,sunRadius);
        rgb=rgb*(1.-top.x*f)+top.x*coat;
    }
    return rgb;
}
