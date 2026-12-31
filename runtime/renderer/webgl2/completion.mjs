// Opt-in throughput measurement. A scheduled draw is not a completed frame.
// Neither the normal render loop nor the inspector needs a GPU readback.
export function createCompletion(gl,gpu){
  const pending=[];
  function mark(){
    gpu.check();
    if(pending.length>=2)throw Error('Fila de medição cheia.');
    const sync=gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0);
    if(!sync)throw Error('A GPU não conseguiu iniciar a medição.');
    pending.push(sync);gl.flush()
  }
  function reset(){
    for(const sync of pending)gl.deleteSync(sync);
    pending.length=0
  }
  function poll(){
    gpu.check();
    let done=0;
    while(pending.length){
      const status=gl.clientWaitSync(pending[0],0,0);
      if(status===gl.TIMEOUT_EXPIRED)break;
      if(status===gl.WAIT_FAILED)throw Error('A GPU não confirmou a medição.');
      gl.deleteSync(pending.shift());done++
    }
    return {done,waiting:pending.length}
  }
  return Object.freeze({mark,poll,reset})
}
