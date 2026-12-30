// This function runs in a dedicated worker. Edits are absolute relative to the
// immutable bake, so cancellation and history never accumulate lighting drift.
function transportSolver(config){
  const {dim,origin,cell,blocks}=config,[X,Y,Z]=dim;
  const points=blocks.map(text=>{
    const bytes=atob(text),ids=new Uint32Array(bytes.length);
    let count=0,sum=0,shift=0;
    for(let i=0;i<bytes.length;i++){
      const b=bytes.charCodeAt(i);sum+=(b&127)<<shift;
      if(b&128)shift+=7;
      else{ids[count++]=sum;shift=0}
    }
    return ids.subarray(0,count)
  });
  const base=new Uint8Array(X*Y*Z);
  for(const ids of points)for(const i of ids)base[i]=1;
  function field(grid,lo,hi){
    // Exact separable squared Euclidean distance transform. The halo keeps
    // unchanged occluders outside the upload region in the minimisation.
    const a=lo.map(x=>Math.max(0,x-12)),[x,y,z]=hi.map((x,i)=>Math.min(x+12,dim[i])-a[i]);
    const data=new Float32Array(x*y*z);
    for(let k=0,o=0;k<z;k++)for(let j=0;j<y;j++){
      let addr=((a[2]+k)*Y+a[1]+j)*X+a[0];
      for(let i=0;i<x;i++)data[o++]=grid[addr++]?0:1e6
    }
    const n=Math.max(x,y,z),v=new Int32Array(n),cuts=new Float64Array(n+1),f=new Float32Array(n);
    function line(at,step,len){
      let k=0;v[0]=0;cuts[0]=-Infinity;cuts[1]=Infinity;f[0]=data[at];
      for(let q=1;q<len;q++){
        f[q]=data[at+step*q];
        let t;
        for(;;){
          const j=v[k];t=((f[q]-f[j])/(q-j)+q+j)*.5;
          if(t>cuts[k])break;
          k--
        }
        v[++k]=q;cuts[k]=t;cuts[k+1]=Infinity
      }
      for(let q=0,j=0;q<len;q++){
        while(cuts[j+1]<q)j++;
        const d=q-v[j];data[at+step*q]=d*d+f[v[j]]
      }
    }
    for(let i=0;i<z*y;i++)line(i*x,1,x);
    for(let i=0;i<z;i++)for(let j=0;j<x;j++)line(i*x*y+j,x,y);
    for(let i=0;i<x*y;i++)line(i,x*y,z);
    const [w,h,d]=hi.map((b,i)=>b-lo[i]),result=new Uint8Array(w*h*d);
    for(let k=0,o=0;k<d;k++)for(let j=0;j<h;j++){
      let b=((lo[2]-a[2]+k)*y+lo[1]-a[1]+j)*x+lo[0]-a[0];
      for(let i=0;i<w;i++)result[o++]=Math.min(96,Math.round(8*Math.sqrt(data[b++])))
    }
    return result
  }
  function move(edits){
    if(!edits.length)return {grid:base};
    const grid=new Uint8Array(base.length),moved=new Map(edits);
    for(const [id,ids] of points.entries()){
      const e=moved.get(id);
      if(!e){for(const i of ids)grid[i]=1;continue}
      const {matrix:m,p,pivot}=e;
      const sx=Math.min(3,Math.ceil(Math.max(1,...[0,3,6].map(j=>Math.hypot(m[j],m[j+1],m[j+2])))-1e-6));
      for(const i of ids){
        const x=i%X,y=Math.floor(i/X)%Y,z=Math.floor(i/(X*Y));
        for(let r=0;r<sx**3;r++){
          const u=(x+(r%sx+.5)/sx)*cell+origin[0]-pivot[0];
          const v=(y+(Math.floor(r/sx)%sx+.5)/sx)*cell+origin[1]-pivot[1];
          const w=(z+(Math.floor(r/(sx*sx))+.5)/sx)*cell+origin[2]-pivot[2];
          const a=Math.floor((p[0]-origin[0]+m[0]*u+m[3]*v+m[6]*w)/cell);
          const b=Math.floor((p[1]-origin[1]+m[1]*u+m[4]*v+m[7]*w)/cell);
          const c=Math.floor((p[2]-origin[2]+m[2]*u+m[5]*v+m[8]*w)/cell);
          if(a>=0&&b>=0&&c>=0&&a<X&&b<Y&&c<Z)grid[(c*Y+b)*X+a]=1
        }
      }
    }
    const low=dim.slice(),high=[0,0,0];
    for(let i=0;i<grid.length;i++)if(grid[i]!==base[i]){
      const x=i%X,y=Math.floor(i/X)%Y,z=Math.floor(i/(X*Y));
      low[0]=Math.min(low[0],x);low[1]=Math.min(low[1],y);low[2]=Math.min(low[2],z);
      high[0]=Math.max(high[0],x+1);high[1]=Math.max(high[1],y+1);high[2]=Math.max(high[2],z+1)
    }
    if(!high[0])return {grid};
    const lo=low.map(v=>Math.max(0,v-12)),hi=high.map((v,i)=>Math.min(dim[i],v+12));
    const prev=field(base,lo,hi),next=field(grid,lo,hi);
    const patch=new Uint8Array(2*next.length);
    for(let i=0;i<next.length;i++){patch[2*i]=prev[i];patch[2*i+1]=next[i]}
    return {grid,patch,lo,size:hi.map((v,i)=>v-lo[i])}
  }
  // Deterministic cosine-weighted first hits. Deposit a signed diffuse bounce
  // on the illuminated side of each receiver. Short visibility rays stop leaks.
  function bounce(grid,lights){
    const stride=6,size=dim.map(d=>Math.ceil(d/stride)),[w,h,d]=size,buffer=new Float32Array(w*h*d*3);
    const inside=(x,y,z)=>x>=0&&x<X&&y>=0&&y<Y&&z>=0&&z<Z;
    const solid=(x,y,z,g)=>g[(Math.floor(z)*Y+Math.floor(y))*X+Math.floor(x)];
    const count=48;
    for(const {q,sign} of lights){
      const g=sign<0?base:grid;
      const u=Math.hypot(...q.u),v=Math.hypot(...q.v);
      const p=q.p.map((x,j)=>(x-origin[j])/cell);
      const gain=sign*4*u*v*q.gain*.40/count;
      for(let k=0;k<count;k++){
        const t=(k+.5)/count,b=k*2.39996323;
        const [dx,dy,dz]=q.normal.map((a,j)=>a*Math.sqrt(1-t)+Math.sqrt(t)*(q.u[j]*Math.cos(b)/u+q.v[j]*Math.sin(b)/v));
        for(let s=1.5;s<14/cell;s+=.75){
          const x=p[0]+dx*s,y=p[1]+dy*s,z=p[2]+dz*s;
          if(!inside(x,y,z))break;
          if(!solid(x,y,z,g))continue;
          const a=x-dx*1.6,l=y-dy*1.6,c=z-dz*1.6;
          for(let iz=Math.max(0,Math.floor(c/stride)-5);iz<Math.min(d,c/stride+5);iz++)
          for(let iy=Math.max(0,Math.floor(l/stride)-5);iy<Math.min(h,l/stride+5);iy++)
          for(let ix=Math.max(0,Math.floor(a/stride)-5);ix<Math.min(w,a/stride+5);ix++){
            const A=(ix+.5)*stride-a,B=(iy+.5)*stride-l,C=(iz+.5)*stride-c;
            const len=Math.hypot(A,B,C),cos=-(dx*A+dy*B+dz*C)/Math.max(1,len);
            if(cos<=0||len>=5*stride)continue;
            let blocked=false;
            for(let r=1;r<len-1;r++){
              if(solid(a+r*A/len,l+r*B/len,c+r*C/len,g)){blocked=true;break}
            }
            if(blocked)continue;
            const weight=gain*cos*(1-len/(5*stride))**2/(Math.PI*(.12+(len*cell)**2));
            const j=((iz*h+iy)*w+ix)*3;
            for(let m=0;m<3;m++)buffer[j+m]+=weight*q.radiance[m]
          }
          break
        }
      }
    }
    const rgb=new Uint8Array(buffer.length);
    for(let i=0;i<rgb.length;i++)rgb[i]=Math.max(0,Math.min(255,128+Math.round(90*Math.sign(buffer[i])*Math.sqrt(Math.abs(buffer[i])))));
    return {rgb,shape:size}
  }
  let previous='',region;
  return ({edits,lights})=>{
    const key=JSON.stringify(edits);
    if(key!==previous){region=move(edits);previous=key}
    const {grid,patch,lo,size}=region;
    const result={patch:patch?.slice(),lo,size};
    if(lights.length)Object.assign(result,bounce(grid,lights));
    return result
  }
}
function startTransport(){
  let solve;
  self.onmessage=e=>{
    if(e.data.config){solve=transportSolver(e.data.config);return}
    const output=solve(e.data);
    self.postMessage({...output,id:e.data.id},[output.patch,output.rgb].filter(Boolean).map(x=>x.buffer))
  }
}

// Keep at most one running and one pending job. Only a complete current revision
// is installed, before any of its probes is captured.
function createTransport(gl,config,notify){
  let worker,latest=0,busy=false,queued=null,patch=null,bounce=null,failed=false;
  const tex=gl.TEXTURE_3D;
  function replace(old,unit,size,data,format,channels){
    if(!data){if(old)gl.deleteTexture(old.handle);return null}
    gl.activeTexture(gl.TEXTURE0+unit);
    const handle=old?.handle||gl.createTexture();
    gl.bindTexture(tex,handle);
    gl.texImage3D(tex,0,format,...size,0,channels,gl.UNSIGNED_BYTE,data);
    gl.texParameteri(tex,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
    for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T,gl.TEXTURE_WRAP_R])gl.texParameteri(tex,k,gl.CLAMP_TO_EDGE);
    if(gl.getError()!==gl.NO_ERROR)throw Error('Memória insuficiente para a prévia');
    return {size,handle}
  }
  function clear(){
    for(const part of [patch,bounce])if(part)gl.deleteTexture(part.handle);
    patch=bounce=null
  }
  function fail(){
    failed=true;worker?.terminate();worker=null;busy=false;queued=null;clear();notify()
  }
  function issue(job){busy=true;worker.postMessage(job)}
  function schedule(edits,lights){
    const id=++latest;
    queued=null;
    if(!edits.length&&!lights.length){clear();notify();return}
    if(failed)return;
    try{
      if(!worker){
        const code=transportSolver.toString()+'\n('+startTransport.toString()+')()';
        const url=URL.createObjectURL(new Blob([code],{type:'text/javascript'}));
        try{worker=new Worker(url)}finally{URL.revokeObjectURL(url)}
        worker.onerror=fail;
        worker.onmessage=({data:r})=>{
          busy=false;
          if(queued){const job=queued;queued=null;issue(job);return}
          if(r.id!==latest){notify();return}
          try{
            patch=replace(patch,12,r.size,r.patch,gl.RG8,gl.RG);
            if(patch)patch.lo=r.lo;
            bounce=replace(bounce,13,r.shape,r.rgb,gl.RGB8,gl.RGB)
          }catch{return fail()}
          notify()
        };
        worker.postMessage({config})
      }
      const job={edits,lights,id};
      if(busy)queued=job;else issue(job)
    }catch{fail()}
  }
  function bind(u){
    gl.uniform1i(u.patchField,patch?12:5);gl.uniform1i(u.bounceField,bounce?13:5);
    gl.uniform1i(u.hasPatch,Number(!!patch));gl.uniform1i(u.hasBounce,Number(!!bounce));
    if(patch){gl.uniform3fv(u.patchLo,patch.lo);gl.uniform3fv(u.patchSize,patch.size)}
    if(patch||bounce)gl.uniform4f(u.volumeInfo,...config.origin,config.cell)
  }
  return {bind,schedule,active:()=>!!(patch||bounce),pending:()=>busy,status:()=>failed?'Prévia parcial · cálculo local indisponível':busy?'A atualizar a iluminação local…':
    [patch?'Oclusão '+patch.size.join('×'):'',bounce?'1 ressalto estimado':''].filter(Boolean).join(' · ')}
}
