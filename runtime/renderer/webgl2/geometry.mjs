import {binary} from '../../resources/binary.mjs';

async function geometry(gl,target,data,{readPart,consumed}){
  if(typeof data==='string'){gl.bufferData(target,binary(data),gl.STATIC_DRAW);return}
  gl.bufferData(target,data.bytes,gl.STATIC_DRAW);
  let offset=0;
  for(const part of data.parts){
    const bytes=binary(await readPart(part));
    gl.bufferSubData(target,offset,bytes);
    offset+=bytes.length;
    consumed?.(part)
  }
  if(offset!==data.bytes)throw Error('Geometria incompleta.')
}

export async function uploadGeometry(gl,assets,resources){
  const vertices=gl.createBuffer(),elements=gl.createBuffer(),pages=new Map();
  gl.bindBuffer(gl.ARRAY_BUFFER,vertices);
  await geometry(gl,gl.ARRAY_BUFFER,assets.mesh,resources);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,elements);
  await geometry(gl,gl.ELEMENT_ARRAY_BUFFER,assets.index,resources);
  if(gl.getError()!==gl.NO_ERROR)throw Error('Falhou a transferência da geometria para a GPU.');
  delete assets.index;delete assets.mesh;
  const indexType=assets.indexSize===2?gl.UNSIGNED_SHORT:gl.UNSIGNED_INT;
  for(const draw of assets.draws){
    const base=draw[7];
    if(pages.has(base))continue;
    const vao=gl.createVertexArray();pages.set(base,vao);gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,elements);
    [[3,0],[3,12],[2,24],[2,32],[4,40]].forEach(([size,offset],i)=>{
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i,size,i===4?gl.UNSIGNED_BYTE:gl.FLOAT,false,44,44*base+offset)
    })
  }
  return {elements,pages,indexType}
}
