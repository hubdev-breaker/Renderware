  vec2 layer=detailLayer[k];
  if(layer.x>=0.){
    vec4 texel;
    vec3 bump;
    if(layer.y>0.){
      vec3 p=restP*layer.y;
      vec3 w=pow(abs(transformed?normalize(transpose(model)*n):n),vec3(4.));w/=dot(w,vec3(1.));
      vec4 a=textureGrad(finishMap,vec3(p.yz,layer.x),sx.yz*layer.y,sy.yz*layer.y);
      vec4 b=textureGrad(finishMap,vec3(p.xz,layer.x),sx.xz*layer.y,sy.xz*layer.y);
      vec4 c=textureGrad(finishMap,vec3(p.xy,layer.x),sx.xy*layer.y,sy.xy*layer.y);
      texel=w.x*a+w.y*b+w.z*c;
      bump=w.x*vec3(0.,2.*a.xy-1.)+w.y*vec3(2.*b.x-1.,0.,2.*b.y-1.)+w.z*vec3(2.*c.xy-1.,0.);
      if(transformed)bump=normalMatrix*bump;
    }else{
      texel=textureGrad(finishMap,vec3(uv.x,1.-uv.y,layer.x),du*vec2(1,-1),dv*vec2(1,-1));
      vec3 t=dx*dv.y-dy*du.y;
      t=normalize(t-n*dot(n,t)+1.e-10)*sign(du.x*dv.y-du.y*dv.x);
      bump=t*(2.*texel.x-1.)-cross(n,t)*(2.*texel.y-1.);
    }
    n=normalize(n+bump-n*dot(bump,n));
    // Perturb the remaining smoothness. An additive roughness offset
    // overwhelms the weak specular response of very matte surfaces.
    s.x=clamp(s.x+(texel.b-.5)*(1.-s.x),.06,1.);
    band=roughBand(s.x);
    base*=texel.a;
  }
