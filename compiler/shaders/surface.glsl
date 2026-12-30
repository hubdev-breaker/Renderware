// Principled subset. Inputs and outputs are linear. Distances use scene units.
float sq(float v){return v*v;}
float f0(float eta){return sq((eta-1.)/(eta+1.));}
float dielectric(float cosine,float eta){
    float c=clamp(cosine,0.,1.);
    float k=eta*eta+c*c-1.;
    if(k<=0.)return 1.;
    float g=sqrt(k);
    return .5*(sq((c-g)/(c+g))+sq((eta*eta*c-g)/(eta*eta*c+g)));
}
vec3 beer(vec3 sigma,float thickness){return exp(-max(vec3(0),sigma)*max(0.,thickness));}
// Anisotropic GGX with correlated Smith masking. Approximate the finite
// angular width of a distant emitter by adding its projected half-vector width.
float lobe(vec3 n,vec3 t,vec3 b,vec3 v,vec3 l,float r,float a,float angle){
    float nv=max(1.e-5,dot(n,v)),nl=dot(n,l);
    if(nl<=0.)return 0.;
    vec3 h=normalize(v+l);
    float aspect=sqrt(max(.1,1.-.9*a));
    vec2 width=max(vec2(.002),r*r*vec2(1./aspect,aspect));
    vec2 alpha=sqrt(width*width+vec2(sq(.5*angle)));
    vec2 xy=vec2(dot(t,h),dot(b,h))/alpha;
    float d=1./(PI*alpha.x*alpha.y*sq(dot(xy,xy)+sq(dot(n,h))));
    float sv=length(vec3(dot(t,v)*width.x,dot(b,v)*width.y,nv));
    float sl=length(vec3(dot(t,l)*width.x,dot(b,l)*width.y,nl));
    return .5*d*nl/max(1.e-6,sv*nl+sl*nv);
}
// Normalised two-exponential radial diffusion. Integrate azimuth analytically
// for a cosine source on a constant-curvature patch, then sample radial CDFs.
float ring(float cosine,float angle){
    float a=cosine*cos(angle),b=sqrt(max(0.,1.-cosine*cosine))*sin(angle);
    if(a>=b)return a;
    if(a<=-b)return 0.;
    float phi=acos(clamp(-a/max(1.e-6,b),-1.,1.));
    return (a*phi+b*sin(phi))/PI;
}
float diffusion(float cosine,float radius,float curvature){
    float sum=0.;
    for(int j=0;j<8;j++){
        // Mean radial travel is .25 d + .75 (3d) = 2.5d.
        float d=-log(1.-(float(j)+.5)/8.)*radius*curvature/2.5;
        sum+=.25*ring(cosine,min(PI,d))+.75*ring(cosine,min(PI,3.*d));
    }
    return sum/8.;
}
vec3 diffuseProfile(float cosine,vec3 radius,float curvature){
    return vec3(diffusion(cosine,radius.r,curvature),diffusion(cosine,radius.g,curvature),
                diffusion(cosine,radius.b,curvature));
}
