import {launchWorker} from './worker.mjs';

// Keep at most one running and one pending job. Only a complete current revision
// is installed, before any of its probes is captured.
export function createTransport(output,config,notify,launch=launchWorker){
  let worker,latest=0,busy=false,queued=null,failed=false,patch=null,bounce=false,clipped=false;
  function clear(){
    output.clear();patch=null;bounce=clipped=false
  }
  // The uploaded result can outlive the worker. An unfinished revision
  // must be solved again if the user re-enables hybrid lighting.
  let closed=false;
  function park(){
    const pending=busy;
    if(worker){
      const old=worker;worker=null;
      old.onmessage=old.onmessageerror=old.onerror=null;
      old.terminate?.()
    }
    busy=false;queued=null;
    if(pending)clear();
    return pending
  }
  function dispose(){
    if(closed)return;
    closed=true;
    if(!park())clear()
  }
  function fail(){
    if(closed)return;
    failed=true;
    if(!park())clear();
    notify()
  }
  function issue(job){busy=true;worker.postMessage(job)}
  function install(r){
    output.publish(r);clipped=!!r.clipped;
    patch=r.patch?{size:r.size}:null;bounce=!!r.rgb
  }
  function start(prime){
    const owner=worker=launch();
    worker.onmessageerror=worker.onerror=()=>{if(owner===worker)fail()};
    worker.onmessage=({data:r})=>{
      if(closed||owner!==worker)return;
      busy=false;
      if(queued){
        const job=queued;queued=null;
        try{issue(job)}catch{fail()}
        return
      }
      if(r.id!==latest){notify();return}
      try{install(r)}catch{return fail()}
      notify()
    };
    worker.postMessage({config,prime})
  }
  function warm(){
    if(closed||worker||failed)return;
    try{start(true)}catch{fail()}
  }
  function schedule(edits,lights,saved){
    if(closed)return;
    const id=++latest;
    queued=null;
    if(!edits.length&&!lights.length){clear();notify();return}
    if(saved){
      try{install(saved())}catch{return fail()}
      notify();return
    }
    if(failed){clear();return}
    try{
      if(!worker)start(false);
      const job={edits,lights,id};
      if(busy)queued=job;else issue(job)
    }catch{fail()}
  }
  function status(){
    return {...(clipped?{clipped}:{}),failed,pending:busy,patch:patch?.size.slice()??null,bounce}
  }
  return {dispose,park,schedule,warm,active:()=>!!(patch||bounce),pending:()=>busy,status}
}
