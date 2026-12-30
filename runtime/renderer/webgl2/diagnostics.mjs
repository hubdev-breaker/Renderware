export function decodeSample(id){
  return {
    kind:!id[3]?'empty':id[2]===255?'local':id[2]?'probe':'uncovered',
    field:Math.max(0,id[3]-1)/254,mix:(id[0]+256*id[1])/65535,dominant:id[2]
  }
}
export function bindChannel(gl,u,channel,probe,capture,measuring){
  gl.uniform1i(u.scan,capture?-1:measuring?8:channel);
  gl.uniform1i(u.focusID,probe)
}
