import {limit} from '../../../contracts/rig.mjs';
import {unit,norm,mul} from '../../../contracts/math.mjs';
import {createFieldTextures} from './transport.mjs';
import {createAllocations} from './allocations.mjs';

export function createLightTextures(gl,assets,side,gpu=createAllocations(gl)){
  const initial=assets.lighting;
  const field=createFieldTextures(gl,assets.occluders,gpu);
  const setUnit=i=>gl.activeTexture(gl.TEXTURE0+i);
  const array=gl.TEXTURE_2D_ARRAY,tex=gl.TEXTURE_2D;
  function texture(i,target){
    setUnit(i);const h=gpu.create('Texture');gl.bindTexture(target,h);return h
  }
  texture(9,tex);
  const data=new Float32Array(96*20);
  gl.texStorage2D(tex,1,gl.RGBA32F,5,96);
  for(const key of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(tex,key,gl.NEAREST);
  // A complete placeholder keeps samplers valid without reserving 144 faces up front.
  let captures=null;
  function placeholder(){
    captures=texture(10,array);
    gl.texStorage3D(array,1,gl.RGBA8,1,1,1)
  }
  placeholder();
  // Revision-local rows use the current probe count. Rest faces use the
  // original source indices even after probes have been deleted or reordered.
  const original=Math.max(1,initial.probes.length);
  let capacity=0,required=original;
  function allocateCaptures(){
    if(capacity===required)return;
    const next=texture(10,array);
    gl.texStorage3D(array,1+Math.floor(Math.log2(side)),gl.RGBA8,side,side,required*6);
    if(!next||gl.getError()!==gl.NO_ERROR){
      gpu.free(next);gl.bindTexture(array,captures);
      throw Error('Sem memória para as sondas. Experimenta Light.')
    }
    gpu.free(captures);captures=next;capacity=required;
    gl.texParameteri(array,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
    for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(array,k,gl.CLAMP_TO_EDGE);
  }
  const fb=gpu.create('Framebuffer'),targets=[[gl.COLOR_ATTACHMENT0,gl.RGBA8],[gl.DEPTH_ATTACHMENT,gl.DEPTH_COMPONENT24]];
  function resizeCapture(){
    gl.bindFramebuffer(gl.FRAMEBUFFER,fb);
    for(const t of targets){
      const r=t[2]??=gpu.create('Renderbuffer');
      gl.bindRenderbuffer(gl.RENDERBUFFER,r);
      gl.renderbufferStorage(gl.RENDERBUFFER,t[1],side,side);
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER,t[0],gl.RENDERBUFFER,r)
    }
    const ok=gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE;
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    if(!ok||gl.getError()!==gl.NO_ERROR)throw Error('Erro na inicialização das sondas.')
  }
  resizeCapture();

  function upload(state,deltas,captured){
    const count=Math.max(1,state.probes.length);
    if(count>limit)throw Error('Excesso de sondas.');
    if(count!==required&&!captured.size){
      // A committed topology change invalidates all previous faces.
      required=count;
      if(capacity){gpu.free(captures);capacity=0;placeholder()}
    }
    data.fill(0);
    deltas.forEach(({q,sign},index)=>{
      const area=4*norm(q.u)*norm(q.v);
      data.set([...q.p,area,...unit(q.normal),Math.max(norm(q.u),norm(q.v)),...mul(q.radiance,q.gain*sign),14,...q.u,0,...q.v,0],20*(24+index))
    });
    state.lights.forEach((q,i)=>data.set([...q.p,0,...unit(q.normal),0,...mul(q.radiance,q.gain),0,...q.u,0,...q.v,0],20*(72+i)));
    state.probes.forEach((q,i)=>data.set([...q.p,q.radius,...q.lo,q.source,...q.hi,captured.get(i)??-1],20*i));
    setUnit(9);gl.texSubImage2D(tex,0,0,0,5,96,gl.RGBA,gl.FLOAT,data)
  }
  function bind(u,stage,{sources,probes,edits,applied,custom,useCaptures,tile}){
    field.bind(u);gl.uniform1i(u.sourceCount,sources);
    gl.uniform1i(u.restFace,scratch?14:2);
    if(stage===4)gl.uniform2i(u.restOffset,tile%12*side,Math.floor(tile/12)*side);
    gl.uniform1i(u.deltaCount,edits);
    gl.uniform1i(u.captureMode,stage);gl.uniform1f(u.curve,initial.curve||1);
    gl.uniform1i(u.rig,9);gl.uniform1i(u.captures,10);
    gl.uniform1i(u.liveCount,probes);gl.uniform1i(u.editCount,applied?0:edits);
    gl.uniform1i(u.customField,Number(custom));gl.uniform1i(u.useCaptures,Number(useCaptures))
  }
  function begin(){gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.viewport(0,0,side,side)}
  let scratch=null;
  function resize(next){
    if(side!==next){
      side=next;
      if(scratch)gpu.free(scratch);
      scratch=null;
      if(capacity){gpu.free(captures);capacity=0;placeholder()}
      resizeCapture()
    }
  }
  function storeRest(tile){
    if(!scratch){
      scratch=texture(14,tex);
      gl.texStorage2D(tex,1,gl.RGBA8,Math.min(12,original*6)*side,Math.ceil(original/2)*side);
      if(!scratch||gl.getError()!==gl.NO_ERROR)throw Error('Memória insuficiente para o reflexo de referência.');
      gl.texParameteri(tex,gl.TEXTURE_MIN_FILTER,gl.NEAREST)
    }
    setUnit(14);
    gl.copyTexSubImage2D(tex,0,tile%12*side,Math.floor(tile/12)*side,0,0,side,side);
  }
  function copyFace({i,f}){
    allocateCaptures();setUnit(10);gl.copyTexSubImage3D(array,0,0,0,i*6+f,0,0,side,side);
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
  }
  function finish(){
    setUnit(10);gl.generateMipmap(array);
    if(gl.getError()!==gl.NO_ERROR)throw Error('Falhou a atualização das sondas.')
  }
  function storage(){
    return {side,faces:capacity*6,rest:scratch?Math.min(12,original*6)*Math.ceil(original/2):0}
  }
  return {storage,upload,field,bind,begin,resize,storeRest,copyFace,finish}
}
