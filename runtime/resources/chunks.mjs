export function checksum(text){
  let a=1,b=0;
  for(let j=0;j<text.length;j+=5552){
    const end=Math.min(text.length,j+5552);
    for(let k=j;k<end;k++){a+=text.charCodeAt(k);b+=a}
    a%=65521;b%=65521
  }
  return ((b<<16)|a)>>>0
}

export async function sourceFrom(data,readPart){
  if(typeof data==='string')return data;
  if(!data.prefix&&data.parts.length===1)return readPart(data.parts[0]);
  const parts=[data.prefix];
  for(const part of data.parts)parts.push(await readPart(part));
  return parts.join('')
}
