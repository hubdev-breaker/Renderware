// World-space detail, filtered in metres per pixel.
#ifdef TRI_SCALE
vec3 mirroredTile(vec2 p,float layer,vec2 gx,vec2 gy){
    vec2 st=1.-abs(mod(p,2.)-1.);
    return textureGrad(grain,vec3(st,layer),gx,gy).rgb;
}
vec3 solidTexture(vec3 p,vec3 n,float layer,vec3 gx,vec3 gy){
    vec3 w=n*n;
    w=w*w;
    w/=dot(w,vec3(1.));
    return w.x*mirroredTile(p.yz,layer,gx.yz,gy.yz)
          +w.y*mirroredTile(p.xz,layer,gx.xz,gy.xz)
          +w.z*mirroredTile(p.xy,layer,gx.xy,gy.xy);
}
#endif
#ifdef MICRO_SURFACE
vec4 corners(vec3 p){
    vec4 a=fract((p.x+vec4(0,1,0,1))*.1031);
    vec4 b=fract((p.y+vec4(0,0,1,1))*.1030);
    vec4 c=vec4(fract(p.z*.0973));
    vec4 j=a*(b+33.33)+b*(c+33.33)+c*(a+33.33);
    return fract((a+b+2.*j)*(c+j));
}
float grain3(vec3 p){
    vec3 cell=floor(p),q=fract(p);
    q=q*q*(3.-2.*q);
    vec4 z=mix(corners(cell),corners(cell+vec3(0,0,1)),q.z);
    return mix(mix(z.x,z.y,q.x),mix(z.z,z.w,q.x),q.y)-.5;
}
float microHeight(vec3 p,float footprint,float density){
    float fine=1.-smoothstep(.001,.0045,footprint);
    float mid=1.-smoothstep(.004,.014,footprint);
    if(density==0.){
        float d=grain3(p*17.);
        float mineral=.11*grain3(p*vec3(4.,4.,9.))+.12*d;
        mineral+=mid*.63*grain3(p*103.+d)+fine*.88*grain3(p*297.);
        return mineral;
    }
    // Fade individual yarns before they reach Nyquist.
    float band=1.-smoothstep(.19,.47,density*footprint);
    vec3 q=vec3(p.x+.47*p.y,p.y-.47*p.x,p.z);
    float slub=grain3(q*vec3(92.,92.,13.));
    float nap=grain3(q*vec3(31.,31.,54.));
    float yarn=0.;
    if(band>0.){
        vec3 w=6.2831853*q*density;
        yarn=band*(.32*cos(w.x+slub)*cos(w.y+.3)+.23*cos(w.z+nap));
    }
    return .21*nap+mid*.42*slub+fine*.53*grain3(q*318.)+yarn;
}
#endif
