import {sourceFrom} from '../../resources/chunks.mjs';
import {binary} from '../../resources/binary.mjs';

export async function uploadTextures(gl,assets,{decode,release,readPart},progress){
  const arr=gl.TEXTURE_2D_ARRAY,tex=gl.TEXTURE_2D;
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);
  gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);
  const activeMaps=new Map();
  function upload(unit,pic,mono=false){
    gl.activeTexture(gl.TEXTURE0+unit);
    const handle=gl.createTexture();
    gl.bindTexture(tex,handle);
    gl.texImage2D(tex,0,mono?gl.R8:gl.RGB8,mono?gl.RED:gl.RGB,gl.UNSIGNED_BYTE,pic);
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
        const handle=upload(unit,pic,unit===4);
        pending.push([unit,handle]);
        release?.(pic);
        if(unit===0){
          const key=['map','mapSmall','indirect'].find(k=>assets[k]===data);
          for(const [x,y,w,h,pixels] of assets.patches[key]||[])gl.texSubImage2D(tex,0,x,y,w,h,gl.RGB,gl.UNSIGNED_BYTE,binary(pixels))
        }
        gl.bindTexture(tex,activeMaps.get(unit)||null);
        if(!handle||gl.getError()!==gl.NO_ERROR)throw Error('Memória insuficiente para mudar a qualidade.')
      }
    }catch(e){
      for(const [unit,handle] of pending){
        if(handle)gl.deleteTexture(handle);
        gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(tex,activeMaps.get(unit)||null)
      }
      throw e
    }
    for(const [unit,handle] of pending){
      if(activeMaps.has(unit))gl.deleteTexture(activeMaps.get(unit));
      gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(tex,handle);
      activeMaps.set(unit,handle)
    }
  }
  gl.activeTexture(gl.TEXTURE1);gl.bindTexture(arr,gl.createTexture());
  gl.texStorage3D(arr,1+Math.floor(Math.log2(assets.side)),gl.RGBA8,assets.side,assets.side,assets.tiles.length);
  for(let i=0;i<assets.tiles.length;i++){
    progress('materiais '+(i+1)+'/'+assets.tiles.length);
    const pic=await decode(assets.tiles[i]);
    gl.texSubImage3D(arr,0,0,0,i,assets.side,assets.side,1,gl.RGBA,gl.UNSIGNED_BYTE,pic);
    release?.(pic)
  }
  gl.generateMipmap(arr);gl.texParameteri(arr,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  const [side,count]=assets.surfaceLayout;
  const finish=binary(await sourceFrom(assets.surfaceData,readPart));
  if(finish.length!==side*side*count*4)throw Error('Mapas de acabamento incompletos.');
  gl.activeTexture(gl.TEXTURE0+8);gl.bindTexture(arr,gl.createTexture());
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
  const fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,tex,slices,0);
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Erro ao preparar a oclusão 3D.');
  gl.bindTexture(volume,gl.createTexture());
  gl.texStorage3D(volume,1,gl.R8,X,Y,Z);
  for(let i=0;i<Z;i++)gl.copyTexSubImage3D(volume,0,0,0,i,(i%assets.pack)*X,Math.floor(i/assets.pack)*Y,X,Y);
  gl.texParameteri(volume,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  for(const axis of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T,gl.TEXTURE_WRAP_R])gl.texParameteri(volume,axis,gl.CLAMP_TO_EDGE);
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.deleteFramebuffer(fb);gl.deleteTexture(slices);
  if(gl.getError()!==gl.NO_ERROR)throw Error('Erro de memória ou formato de textura WebGL.');
  return loadMaps
}
