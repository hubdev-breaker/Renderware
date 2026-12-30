import {checksum,sourceFrom} from '../runtime/resources/chunks.mjs';

export function createResources(folder){
  // Classic script shards also work from extracted folders using file://.
  // The script element owns the payload, so late retries cannot replace a newer part.
  function loadPart([file,length,sum],retry=false){
    const path=folder+file;
    return new Promise((resolve,reject)=>{
      const script=document.createElement('script');
      const timer=setTimeout(finish,25000);
      function finish(){
        clearTimeout(timer);
        script.onload=script.onerror=null;
        const text=script.payload;
        delete script.payload;script.remove();
        if(text?.length===length&&checksum(text)===sum)resolve(text);
        else reject(Error('Falhou '+path+'. Confirma a extração completa do ZIP.'))
      }
      script.src=path+(retry?'?retry=1':'');
      script.onload=script.onerror=finish;
      document.head.append(script)
    })
  }
  async function readPart(part){
    if(folder===null){
      const [file,length,sum]=part;
      const text=document.getElementById('data-'+file)?.textContent;
      if(text?.length!==length||checksum(text)!==sum)throw Error('Dados incompletos. Volta a descarregar o HTML.');
      return text
    }
    try{return await loadPart(part)}catch{return loadPart(part,true)}
  }
  const source=data=>sourceFrom(data,readPart);
  function consumed(part){
    if(folder===null)document.getElementById('data-'+part[0]).remove()
  }
  async function decode(data){
    const url=await source(data);
    return new Promise((resolve,reject)=>{
      const image=new Image();
      const timer=setTimeout(()=>finish(false),30000);
      function finish(ok){
        clearTimeout(timer);image.onload=image.onerror=null;
        if(ok)resolve(image);else reject(Error('Não foi possível descodificar uma textura.'))
      }
      image.onload=()=>finish(true);image.onerror=()=>finish(false);
      image.src=url
    })
  }
  return {source,readPart,decode,consumed,release:pic=>pic.removeAttribute('src')}
}
