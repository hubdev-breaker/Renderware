import {binary} from '../runtime/resources/binary.mjs';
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
  async function decode(data){
    // Avoid assembling a multi-megabyte data URL and holding it in the
    // browser's image cache. Blob parts are independent base64 quanta.
    if(typeof createImageBitmap==='function'){
      const parts=[];
      let prefix;
      if(typeof data==='string'){
        const at=data.indexOf(',');
        prefix=data.slice(0,at+1);parts.push(binary(data.slice(at+1)))
      }else{
        prefix=data.prefix;
        for(const part of data.parts)parts.push(binary(await readPart(part)))
      }
      const blob=new Blob(parts,{type:prefix.slice(5,prefix.indexOf(';'))});
      parts.length=0;
      const bitmap=createImageBitmap(blob,{colorSpaceConversion:'none',premultiplyAlpha:'none'});
      return new Promise((resolve,reject)=>{
        let expired=false;
        const timer=setTimeout(()=>{
          expired=true;
          reject(Error('Tempo excedido ao descodificar uma textura.'))
        },30000);
        bitmap.then(pic=>{
          clearTimeout(timer);
          if(expired)pic.close();else resolve(pic)
        },error=>{clearTimeout(timer);reject(error)})
      })
    }
    const url=await source(data);
    return new Promise((resolve,reject)=>{
      const image=new Image();
      const timer=setTimeout(()=>finish(false),30000);
      function finish(ok){
        clearTimeout(timer);image.onload=image.onerror=null;
        if(ok)resolve(image);else{image.removeAttribute('src');reject(Error('Não foi possível descodificar uma textura.'))}
      }
      image.onload=()=>finish(true);image.onerror=()=>finish(false);
      image.src=url
    })
  }
  // The single-view application can drop one-shot inline nodes after startup.
  // Shared loaders never release their DOM implicitly during an engine upload.
  function releaseStartup({mesh,index,surfaceData,tiles,lut,distance,localMap,refs,correction,...others}){
    if(folder!==null)return;
    const once=new Set();
    for(const item of [mesh,index,surfaceData,...tiles,lut,distance,localMap,correction?.atlas,correction?.patch])
      for(const [file] of item?.parts||[])once.add(file);
    for(const item of [...Object.values(others),...Object.values(refs||{})])
      for(const [file] of item?.parts||[])once.delete(file);
    for(const file of once)document.getElementById('data-'+file)?.remove()
  }
  return {source,readPart,decode,releaseStartup,release:pic=>pic.close?pic.close():pic.removeAttribute('src')}
}
