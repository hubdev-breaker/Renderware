// Uniform locations are local to a linked program and this context.
export function createPrograms(gl,assets){
  const programs=new Map();
  return function programFor(name,sparse,adapt,hybrid){
    const id=name+(hybrid?'-hybrid':'')+(sparse?'-compact':'')+(adapt?'-adaptive':'');
    if(programs.has(id))return programs.get(id);
    const prog=gl.createProgram();
    try {
      const shaders=adapt?(sparse?assets.combinedFS:assets.adaptiveFS):(sparse?assets.compactFS:assets.fs);
      for(const [k,code] of [[gl.VERTEX_SHADER,assets.vs],[gl.FRAGMENT_SHADER,name==='local'?assets.localFS:shaders[name]]]){
        const shader=gl.createShader(k);
        gl.shaderSource(shader,hybrid&&k===gl.FRAGMENT_SHADER?code.replace('\n','\n#define RW_HYBRID\n'):code);gl.compileShader(shader);
        gl.attachShader(prog,shader);gl.deleteShader(shader);
        if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader))
      }
      gl.linkProgram(prog);
      if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
      const locations={};
      for(const key of ['eye','R','U','F','scale','shift','diffuseOnly','light','grain','viewLut','environmentMap','sunVisibility','distances','component','localMap','reflectionPass','viewport','planarMap','scan','sourceCount','deltaCount','restFace','restOffset','liveCount','editCount','rig','captures','finishMap','customField','useCaptures','hasPlane','focusID','captureMode','curve','patchField','bounceField','hasPatch','hasBounce','patchLo','patchSize','volumeInfo','transformed','pivot','center','model','normalMatrix'])
        locations[key]=gl.getUniformLocation(prog,key);
      const item={prog,locations};programs.set(id,item);return item
    }catch(e){gl.deleteProgram(prog);throw e}
  }
}
