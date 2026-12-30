import {launchWorker} from './worker.mjs';

// Keep at most one running and one pending job. Only a complete current revision
// is installed, before any of its probes is captured.
export function createTransport(output,config,notify,launch=launchWorker){
  let worker,latest=0,busy=false,queued=null,failed=false,patch=null,bounce=false;
  function clear(){
    output.clear();patch=null;bounce=false
  }
  function fail(){
    failed=true;worker?.terminate();worker=null;busy=false;queued=null;clear();notify()
  }
  function issue(job){busy=true;worker.postMessage(job)}
  function start(prime){
    worker=launch();
    worker.onerror=fail;
    worker.onmessage=({data:r})=>{
      busy=false;
      if(queued){const job=queued;queued=null;issue(job);return}
      if(r.id!==latest){notify();return}
      try{
        output.publish(r);
        patch=r.patch?{size:r.size}:null;bounce=!!r.rgb
      }catch{return fail()}
      notify()
    };
    worker.postMessage({config,prime})
  }
  function warm(){
    if(worker||failed)return;
    try{start(true)}catch{fail()}
  }
  function schedule(edits,lights){
    const id=++latest;
    queued=null;
    if(!edits.length&&!lights.length){clear();notify();return}
    if(failed)return;
    try{
      if(!worker)start(false);
      const job={edits,lights,id};
      if(busy)queued=job;else issue(job)
    }catch{fail()}
  }
  function status(){
    return {failed,pending:busy,patch:patch?.size.slice()??null,bounce}
  }
  return {schedule,warm,active:()=>!!(patch||bounce),pending:()=>busy,status}
}
