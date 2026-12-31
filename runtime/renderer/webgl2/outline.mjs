// A depth silhouette and triangle edges for the one selected draw. The main
// depth buffer rejects occluded fragments. Nothing is added to probe captures.
export function selectionPass(gl,assets,pages,elements,indexType,gpu){
  let mesh,screen,mask,depth,lines,last=-1,w=0,h=0;
  function link(vs,fs){
    const prog=gpu.create('Program');
    for(const [type,code] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){
      const s=gpu.create('Shader',type);
      try{gl.shaderSource(s,code);gl.compileShader(s);gl.attachShader(prog,s)}
      finally{gpu.free(s)}
      if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
    }
    gl.linkProgram(prog);
    if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
    return prog
  }
  function init(){
    mesh=link(assets.vs,`#version 300 es
precision highp float;
out vec4 pixel;
void main(){pixel=vec4(.37,1.,.81,.14);}`);
    screen=link(`#version 300 es
void main(){gl_Position=vec4(vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.,0.,1.);}`,`#version 300 es
precision highp float;
uniform highp sampler2D shape;
uniform float sizePx;
out vec4 pixel;
void main(){
  vec2 texel=1./vec2(textureSize(shape,0));
  vec2 uv=gl_FragCoord.xy*texel;
  float z=texture(shape,uv).r;
  if(z>=1.)discard;
  float border=0.;
  for(int i=0;i<8;i++){
    float a=float(i)*.785398163;
    float d=texture(shape,uv+vec2(cos(a),sin(a))*sizePx*texel).r;
    border=max(border,smoothstep(.045,.15,(d-z)/max(1.e-5,1.-z)));
  }
  gl_FragDepth=max(0.,z-0.000002);
  pixel=vec4(.29,1.,.79,.055+border*.93);
}`);
    mask=gpu.create('Framebuffer');lines=gpu.create('Buffer')
  }
  function target(size){
    gl.activeTexture(gl.TEXTURE0+11);
    gl.bindFramebuffer(gl.FRAMEBUFFER,mask);
    gl.bindTexture(gl.TEXTURE_2D,null);
    if(w===size.width&&h===size.height)return;
    w=size.width;h=size.height;
    if(depth)gpu.free(depth);
    depth=gpu.create('Texture');gl.bindTexture(gl.TEXTURE_2D,depth);
    gl.texStorage2D(gl.TEXTURE_2D,1,gl.DEPTH_COMPONENT24,w,h);
    for(const k of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,gl.NEAREST);
    for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE);
    gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,depth,0);
    gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE);
    if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Falha ao criar o contorno.');
    gl.bindTexture(gl.TEXTURE_2D,null)
  }
  return function outline(id,edit,cam,program,size){
    if(id<0)return;
    if(!mesh)init();
    const [offset,count,x,y,z,,,base]=assets.draws[id];
    const loc=k=>gl.getUniformLocation(mesh,k);
    target(size);gl.clear(gl.DEPTH_BUFFER_BIT);gl.useProgram(mesh);
    for(const k of ['eye','R','U','F'])gl.uniform3fv(loc(k),cam[k]);
    for(const k of ['scale','shift'])gl.uniform2fv(loc(k),cam[k]);
    gl.uniform1i(loc('transformed'),Number(!!edit));
    if(edit){
      gl.uniform3f(loc('pivot'),x,y,z);gl.uniform3fv(loc('center'),edit.p);
      gl.uniformMatrix3fv(loc('model'),false,edit.matrix)
    }
    gl.bindVertexArray(pages.get(base));gl.drawElements(gl.TRIANGLES,count,indexType,offset);
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.depthMask(false);gl.depthFunc(gl.LEQUAL);
    gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
    gl.bindTexture(gl.TEXTURE_2D,depth);gl.useProgram(screen);
    gl.uniform1i(gl.getUniformLocation(screen,'shape'),11);
    gl.uniform1f(gl.getUniformLocation(screen,'sizePx'),Math.max(2,2*w/size.cssWidth));
    gl.drawArrays(gl.TRIANGLES,0,3);
    gl.useProgram(mesh);
    if(last!==id){
      const Type=assets.indexSize===2?Uint16Array:Uint32Array;
      const faces=new Type(count),edges=new Type(2*count);
      gl.getBufferSubData(gl.ELEMENT_ARRAY_BUFFER,offset,faces);
      for(let j=0;j<count;j++){
        edges[j*2]=faces[j];edges[j*2+1]=faces[j%3===2?j-2:j+1]
      }
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,lines);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,edges,gl.STATIC_DRAW);last=id
    }else gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,lines);
    gl.drawElements(gl.LINES,2*count,indexType,0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,elements);
    gl.disable(gl.BLEND);gl.depthMask(true);gl.depthFunc(gl.LESS);gl.useProgram(program)
  }
}
