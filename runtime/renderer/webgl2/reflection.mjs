export function createPlanarTarget(gl){
  const tex=gl.TEXTURE_2D;
  let mirror=null;
  function releaseMirror(){
    if(!mirror)return;
    gl.deleteFramebuffer(mirror.fb);gl.deleteTexture(mirror.color);gl.deleteRenderbuffer(mirror.depth);
    mirror=null
  }
  function reflectionTarget(viewRect,mode){
    const [, ,width,height]=viewRect;
    const ratio=Math.min(mode==='maximum' ? .75 : .5,1024/Math.max(width,height));
    const w=Math.max(1,Math.floor(width*ratio)),h=Math.max(1,Math.floor(height*ratio));
    if(mirror?.w===w&&mirror.h===h)return mirror;
    releaseMirror();
    const target=gl.createFramebuffer(),color=gl.createTexture(),depth=gl.createRenderbuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER,target);
    gl.activeTexture(gl.TEXTURE7);gl.bindTexture(tex,color);
    gl.texStorage2D(tex,1+Math.floor(Math.log2(Math.max(w,h))),gl.RGBA8,w,h);
    gl.texParameteri(tex,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(tex,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(tex,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,tex,color,0);
    gl.bindRenderbuffer(gl.RENDERBUFFER,depth);
    gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,w,h);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,depth);
    const status=gl.checkFramebufferStatus(gl.FRAMEBUFFER);
    const ok=gl.getError()===gl.NO_ERROR&&status===gl.FRAMEBUFFER_COMPLETE;
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    mirror={w,h,fb:target,color,depth};
    if(!ok){
      releaseMirror();
      throw Error('Sem memória para o reflexo planar. Seleciona Light.')
    }
    return mirror
  }
  return {reflectionTarget,releaseMirror}
}
