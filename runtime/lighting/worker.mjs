import {transportSolver} from './solver.mjs';

function startTransport(){
  let solve;
  self.onmessage=e=>{
    if(e.data.config){
      solve=transportSolver(e.data.config);
      if(e.data.prime)solve({edits:[],lights:[]});
      return
    }
    const output=solve(e.data);
    self.postMessage({...output,id:e.data.id},[output.patch,output.rgb].filter(Boolean).map(x=>x.buffer))
  }
}

export function launchWorker(){
  const code=transportSolver.toString()+'\n('+startTransport.toString()+')()';
  const url=URL.createObjectURL(new Blob([code],{type:'text/javascript'}));
  try{return new Worker(url)}finally{URL.revokeObjectURL(url)}
}
