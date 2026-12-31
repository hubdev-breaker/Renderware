// One registry per context owner. Record only successful allocations, never draws.
export function createAllocations(gl){
  const live=new Map();
  let closed=false;
  function check(){
    if(closed)throw Error('Sessão de renderização encerrada.')
  }
  function create(kind,...args){
    check();
    const handle=gl['create'+kind](...args);
    if(handle===null)throw Error('WebGL sem recursos para '+kind+'.');
    if(handle)live.set(handle,kind);
    return handle
  }
  function free(handle){
    const kind=live.get(handle);
    if(kind){
      live.delete(handle);
      gl['delete'+kind](handle)
    }
  }
  function dispose(){
    if(closed)return;
    closed=true;
    gl.useProgram(null);
    gl.bindVertexArray(null);
    for(const handle of [...live.keys()].reverse())free(handle)
  }
  return {create,free,dispose,check,closed:()=>closed}
}
