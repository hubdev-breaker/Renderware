// Uniform locations are local to a linked program and this context.
export function createPrograms(gl,assets,gpu){
  const programs=new Map();
  let active=null;
  // Keep the displayed program alive during a pending or failed map switch.
  // At most four regular programs plus the two local variants remain resident.
  function programFor(name,sparse,adapt,hybrid){
    const id=name+(hybrid?'-hybrid':'')+(sparse?'-compact':'')+(adapt?'-adaptive':'');
    const hit=programs.get(id);
    if(hit){
      if(hit!==active){programs.delete(id);programs.set(id,hit)}
      return hit
    }
    const prog=gpu.create('Program');
    const attached=[];
    try {
      const shaders=adapt?(sparse?assets.combinedFS:assets.adaptiveFS):(sparse?assets.compactFS:assets.fs);
      for(const [k,code] of [[gl.VERTEX_SHADER,assets.vs],[gl.FRAGMENT_SHADER,name==='local'?assets.localFS:shaders[name]]]){
        const shader=gpu.create('Shader',k);attached.push(shader);
        gl.shaderSource(shader,hybrid&&k===gl.FRAGMENT_SHADER?code.replace('\n','\n#define RW_HYBRID\n'):code);gl.compileShader(shader);
        gl.attachShader(prog,shader)
      }
      gl.linkProgram(prog);
      if(!gl.getProgramParameter(prog,gl.LINK_STATUS)){
        throw Error(attached.map(s=>gl.getShaderInfoLog(s)).filter(Boolean).join(' ')||gl.getProgramInfoLog(prog))
      }
      const locations={};
      for(const key of ['eye','R','U','F','scale','shift','diffuseOnly','light','grain','viewLut','environmentMap','sunVisibility','distances','component','localMap','reflectionPass','viewport','planarMap','scan','sourceCount','deltaCount','restFace','restOffset','liveCount','editCount','rig','captures','finishMap','customField','useCaptures','hasPlane','focusID','captureMode','curve','patchField','bounceField','hasPatch','hasBounce','patchLo','patchSize','volumeInfo','transformed','pivot','center','model','normalMatrix'])
        locations[key]=gl.getUniformLocation(prog,key);
      const item={prog,locations,local:name==='local'};
      programs.set(id,item);
      if(!item.local&&[...programs.values()].filter(p=>!p.local).length>4){
        for(const [key,entry] of programs){
          if(entry!==active&&!entry.local){
            programs.delete(key);gpu.free(entry.prog);break
          }
        }
      }
      return item
    }catch(e){gpu.free(prog);throw e}
    finally{
      for(const shader of attached){
        if(programs.has(id))gl.detachShader(prog,shader);
        gpu.free(shader)
      }
    }
  }
  programFor.activate=item=>{active=item};
  return programFor
}
