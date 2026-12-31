// Each non-final slice ends on a complete base64 quantum. Keep the
// compatibility decoder's temporary binary string below 48 KiB.
export function binary(text){
  if(typeof Uint8Array.fromBase64==='function')return Uint8Array.fromBase64(text);
  const tail=text.endsWith('==')?2:text.endsWith('=')?1:0;
  const bytes=new Uint8Array(Math.floor(text.length*3/4)-tail);
  let offset=0;
  for(let i=0;i<text.length;i+=65536){
    const raw=atob(text.slice(i,i+65536));
    for(let j=0;j<raw.length;j++)bytes[offset++]=raw.charCodeAt(j)
  }
  if(offset!==bytes.length)throw Error('Dados binários incompletos.');
  return bytes
}
