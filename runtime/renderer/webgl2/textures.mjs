import {sourceFrom} from '../../resources/chunks.mjs';
import {binary} from '../../resources/binary.mjs';

export async function uploadTextures(gl,assets,{decode,release,readPart},progress,gpu){
  const arr=gl.TEXTURE_2D_ARRAY,tex=gl.TEXTURE_2D;
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);
  gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);
  const activeMaps=new Map(),sizes=new Map();
  function upload(unit,pic,mono=false){
    gpu.check();
    gl.activeTexture(gl.TEXTURE0+unit);
    const handle=gpu.create('Texture');
    gl.bindTexture(tex,handle);
    try{
      gl.texImage2D(tex,0,mono?gl.R8:gl.RGB8,mono?gl.RED:gl.RGB,gl.UNSIGNED_BYTE,pic)
    }catch(e){gpu.free(handle);throw e}
    gl.texParameteri(tex,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
    gl.texParameteri(tex,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
    gl.texParameteri(tex,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    return handle
  }
  // Decode one map at a time. Restore live bindings while awaiting the next
  // part. Publish the complete set together, or leave the old set untouched.
  async function loadMaps(changes){
    const pending=[];
    try{
      for(const [unit,data] of changes){
        progress(({0:'luz difusa',3:'reflexos',4:'visibilidade solar'})[unit]);
        const pic=await decode(data);
        let handle;
        try{
          handle=upload(unit,pic,unit===4);
          pending.push([unit,handle,[pic.naturalWidth||pic.width,pic.naturalHeight||pic.height]])
        }finally{
          release?.(pic);
          if(!handle&&!gpu.closed())gl.bindTexture(tex,activeMaps.get(unit)||null)
        }
        if(unit===0){
          const key=['map','mapSmall','indirect'].find(k=>assets[k]===data);
          for(const [x,y,w,h,pixels] of assets.patches[key]||[])gl.texSubImage2D(tex,0,x,y,w,h,gl.RGB,gl.UNSIGNED_BYTE,binary(pixels))
        }
        gl.bindTexture(tex,activeMaps.get(unit)||null);
        if(!handle||gl.getError()!==gl.NO_ERROR)throw Error('Memória insuficiente para mudar a qualidade.')
      }
    }catch(e){
      for(const [unit,handle] of pending){
        if(gpu.closed())break;
        gpu.free(handle);
        gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(tex,activeMaps.get(unit)||null)
      }
      throw e
    }
    for(const [unit,handle,shape] of pending){
      sizes.set(unit,shape);
      if(activeMaps.has(unit))gpu.free(activeMaps.get(unit));
      gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(tex,handle);
      activeMaps.set(unit,handle)
    }
  }
  gl.activeTexture(gl.TEXTURE1);gl.bindTexture(arr,gpu.create('Texture'));
  gl.texStorage3D(arr,1+Math.floor(Math.log2(assets.side)),gl.RGBA8,assets.side,assets.side,assets.tiles.length);
  if(gl.getError()!==gl.NO_ERROR)throw Error('Memória insuficiente para a matriz de materiais.');
  // Bound in-flight decoded surfaces without a blocking gl.finish().
  let submitted=0;
  for(let i=0;i<assets.tiles.length;i++){
    progress('materiais '+(i+1)+'/'+assets.tiles.length);
    const pic=await decode(assets.tiles[i]);
    try{
      gl.texSubImage3D(arr,0,0,0,i,assets.side,assets.side,1,gl.RGBA,gl.UNSIGNED_BYTE,pic)
    }finally{release?.(pic)}
    submitted+=4*assets.side*assets.side;
    if(submitted>=16*1024*1024&&i+1<assets.tiles.length){
      if(gl.getError()!==gl.NO_ERROR)throw Error('Erro na transferência de materiais.');
      const fence=gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0);
      if(fence){
        try{
          gl.flush();
          let status;
          const start=performance.now();
          while((status=gl.clientWaitSync(fence,0,0))===gl.TIMEOUT_EXPIRED){
            if(performance.now()-start>30000)throw Error('A GPU não concluiu a transferência de materiais.');
            await new Promise(resolve=>setTimeout(resolve,0))
          }
          if(status===gl.WAIT_FAILED)throw Error('Falhou a transferência de materiais.')
        }finally{gl.deleteSync(fence)}
      }
      submitted=0
    }
  }
  gl.generateMipmap(arr);gl.texParameteri(arr,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  const [side,count]=assets.surfaceLayout;
  const finish=binary(await sourceFrom(assets.surfaceData,readPart));
  if(finish.length!==side*side*count*4)throw Error('Mapas de acabamento incompletos.');
  gl.activeTexture(gl.TEXTURE0+8);gl.bindTexture(arr,gpu.create('Texture'));
  gl.texStorage3D(arr,1+Math.floor(Math.log2(side)),gl.RGBA8,side,side,count);
  gl.texSubImage3D(arr,0,0,0,0,side,side,count,gl.RGBA,gl.UNSIGNED_BYTE,finish);
  gl.generateMipmap(arr);
  gl.enable(gl.DEPTH_TEST);
  progress('cor e superfícies');
  async function fixed(unit,source,mono=false){
    const picture=await decode(source);
    try{return upload(unit,picture,mono)}finally{release?.(picture)}
  }
  await fixed(2,assets.lut);
  if(assets.localMap)await fixed(6,assets.localMap);
  // Unpack the R8 distance slices once. The GPU interpolates all three axes.
  const [X,Y,Z]=assets.grid,volume=gl.TEXTURE_3D;
  progress('oclusão 3D');
  const slices=await fixed(5,assets.distance,true);
  const fb=gpu.create('Framebuffer');gl.bindFramebuffer(gl.FRAMEBUFFER,fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,tex,slices,0);
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Erro ao preparar a oclusão 3D.');
  gl.bindTexture(volume,gpu.create('Texture'));
  gl.texStorage3D(volume,1,gl.R8,X,Y,Z);
  for(let i=0;i<Z;i++)gl.copyTexSubImage3D(volume,0,0,0,i,(i%assets.pack)*X,Math.floor(i/assets.pack)*Y,X,Y);
  gl.texParameteri(volume,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  for(const axis of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T,gl.TEXTURE_WRAP_R])gl.texParameteri(volume,axis,gl.CLAMP_TO_EDGE);
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);gpu.free(fb);gpu.free(slices);
  if(gl.getError()!==gl.NO_ERROR)throw Error('Erro de memória ou formato de textura WebGL.');
  return {loadMaps,dimensions:unit=>sizes.get(unit)?.slice()}
}
