export function createFieldTextures(gl,config,gpu){
  let patch=null,bounce=null;
  const tex=gl.TEXTURE_3D;
  function replace(old,unit,size,data,format,channels,type=gl.UNSIGNED_BYTE){
    if(!data){if(old)gpu.free(old.handle);return null}
    gl.activeTexture(gl.TEXTURE0+unit);
    const handle=old?.handle||gpu.create('Texture');
    gl.bindTexture(tex,handle);
    try{
      if(old&&size.every((n,i)=>n===old.size[i])){
        gl.texSubImage3D(tex,0,0,0,0,...size,channels,type,data)
      }else{
        gl.texImage3D(tex,0,format,...size,0,channels,type,data);
        gl.texParameteri(tex,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
        for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T,gl.TEXTURE_WRAP_R])gl.texParameteri(tex,k,gl.CLAMP_TO_EDGE)
      }
      if(gl.getError()!==gl.NO_ERROR)throw Error('Memória insuficiente para a prévia');
      return {size,handle}
    }catch(e){
      if(!old)gpu.free(handle);
      throw e
    }
  }
  function clear(){
    for(const part of [patch,bounce])if(part)gpu.free(part.handle);
    patch=bounce=null
  }
  function publish(r){
    patch=replace(patch,12,r.size,r.patch,gl.RG8,gl.RG);
    if(patch)patch.lo=r.lo;
    bounce=replace(bounce,13,r.shape,r.rgb,gl.RGBA16F,gl.RGBA,gl.FLOAT)
  }
  function bind(u){
    gl.uniform1i(u.patchField,patch?12:5);gl.uniform1i(u.bounceField,bounce?13:5);
    gl.uniform1i(u.hasPatch,Number(!!patch));gl.uniform1i(u.hasBounce,Number(!!bounce));
    if(patch){gl.uniform3fv(u.patchLo,patch.lo);gl.uniform3fv(u.patchSize,patch.size)}
    if(patch||bounce)gl.uniform4f(u.volumeInfo,...config.origin,config.cell)
  }
  return {publish,clear,bind}
}
