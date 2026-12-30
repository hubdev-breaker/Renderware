// Classic script shards also work from extracted folders using file://.
// The script element owns the payload, so late retries cannot replace a newer part.
function checksum(text){
  let a=1,b=0;
  for(let j=0;j<text.length;j+=5552){
    const end=Math.min(text.length,j+5552);
    for(let k=j;k<end;k++){a+=text.charCodeAt(k);b+=a}
    a%=65521;b%=65521
  }
  return ((b<<16)|a)>>>0
}
function loadPart([file,length,sum],retry=false){
  const path=assets.folder+file;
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
  if(assets.folder===null){
    const [file,length,sum]=part;
    const text=document.getElementById('data-'+file)?.textContent;
    if(text?.length!==length||checksum(text)!==sum)throw Error('Dados incompletos. Volta a descarregar o HTML.');
    return text
  }
  try{return await loadPart(part)}catch{return loadPart(part,true)}
}
async function source(data){
  if(typeof data==='string')return data;
  const parts=[data.prefix];
  for(const part of data.parts)parts.push(await readPart(part));
  return parts.join('')
}
async function geometry(gl,target,data){
  if(typeof data==='string'){gl.bufferData(target,binary(data),gl.STATIC_DRAW);return}
  gl.bufferData(target,data.bytes,gl.STATIC_DRAW);
  let offset=0;
  for(const part of data.parts){
    const bytes=binary(await readPart(part));
    gl.bufferSubData(target,offset,bytes);
    offset+=bytes.length;
    if(assets.folder===null)document.getElementById('data-'+part[0]).remove()
  }
  if(offset!==data.bytes)throw Error('Geometria incompleta.')
}
