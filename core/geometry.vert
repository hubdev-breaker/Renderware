#version 300 es
precision highp float;
precision highp int;
layout(location=0) in vec3 pos;
layout(location=1) in vec3 normal;
layout(location=2) in vec2 chart;
layout(location=3) in vec2 detail;
layout(location=4) in vec4 tint;
uniform vec3 eye,R,U,F;
uniform vec2 scale,shift;
out vec3 P,N,albedo;
out vec2 uv;
centroid out vec2 lm;
flat out int k;
void main(){
  vec3 d=pos-eye;
  float z=dot(d,F);
  gl_Position=vec4(scale*vec2(dot(d,R),dot(d,U)),1.002002*z-.06006,z);
  gl_Position.xy+=shift*z;
  P=pos;N=normal;albedo=tint.rgb/255.;lm=chart;uv=detail;k=int(tint.a+.5);
}
