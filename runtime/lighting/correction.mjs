import {binary} from '../resources/binary.mjs';

// One occupancy bit per float. Read little-endian values in atlas order.
// The browser uploads the same Float32 values produced by the live solver.
export function unpackCorrection(record,side){
  const bits=2*side*side,raw=binary(record.atlas),values=new DataView(raw.buffer,raw.byteOffset,raw.byteLength);
  if(raw.length<bits)throw Error('Truncated transport mask');
  const rgb=new Float32Array(8*bits);
  let cursor=bits;
  for(let i=0;i<bits;i++){
    for(let mask=raw[i];mask;mask&=mask-1){
      const k=31-Math.clz32(mask&-mask);
      const value=values.getFloat32(cursor,true);
      if(!Number.isFinite(value))throw Error('Invalid transport sample');
      rgb[i*8+k]=value;cursor+=4
    }
  }
  if(cursor!==raw.length)throw Error('Oversized transport atlas');
  const {lo,size}=record,patch=record.patch?binary(record.patch):undefined;
  if((patch?.length??0)!==(size?2*size[0]*size[1]*size[2]:0))throw Error('Invalid transport patch');
  return {linear:true,shape:[side,side,4],rgb,lo,size,patch}
}
