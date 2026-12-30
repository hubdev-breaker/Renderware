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
  // One bit per half-cell. Combining casts is a union, even across draws.
  const masks=config.masks.map(text=>atob(text));
  function merge(grid,id){
    const ids=points[id],bits=masks[id];
    if(bits.length!==ids.length)throw Error('Invalid subcell mask');
    for(let j=0;j<ids.length;j++)grid[ids[j]]|=bits.charCodeAt(j)
  }
  for(let id=0;id<points.length;id++)merge(base,id);
  function field(grid,lo,hi,dims=dim){
    const [X,Y]=dims;
    // Exact separable squared Euclidean distance transform. The halo keeps
    // unchanged occluders outside the upload region in the minimisation.
    const a=lo.map(x=>Math.max(0,x-12)),[x,y,z]=hi.map((x,i)=>Math.min(x+12,dims[i])-a[i]);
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
      if(!e){merge(grid,id);continue}
      if(e.hidden)continue;
      const {matrix:m,p,pivot}=e;
      const sx=Math.min(3,Math.ceil(Math.max(1,...[0,3,6].map(j=>Math.hypot(m[j],m[j+1],m[j+2])))-1e-6));
      for(let j=0;j<ids.length;j++){
        const i=ids[j],x=i%X,y=Math.floor(i/X)%Y,z=Math.floor(i/(X*Y));
        for(let bits=masks[id].charCodeAt(j);bits;bits&=bits-1){
          const k=31-Math.clz32(bits&-bits);
          for(let r=0;r<sx**3;r++){
            const u=(x+.5*((k&1)+(r%sx+.5)/sx))*cell+origin[0]-pivot[0];
            const v=(y+.5*(((k>>1)&1)+(Math.floor(r/sx)%sx+.5)/sx))*cell+origin[1]-pivot[1];
            const w=(z+.5*((k>>2)+(Math.floor(r/(sx*sx))+.5)/sx))*cell+origin[2]-pivot[2];
            const a=Math.floor(2*(p[0]-origin[0]+m[0]*u+m[3]*v+m[6]*w)/cell);
            const b=Math.floor(2*(p[1]-origin[1]+m[1]*u+m[4]*v+m[7]*w)/cell);
            const c=Math.floor(2*(p[2]-origin[2]+m[2]*u+m[5]*v+m[8]*w)/cell);
            if(a>=0&&b>=0&&c>=0&&a<2*X&&b<2*Y&&c<2*Z)
              grid[((c>>1)*Y+(b>>1))*X+(a>>1)]|=1<<((a&1)|((b&1)<<1)|((c&1)<<2))
          }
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
    return {grid,patch,lo,low,high,size:hi.map((v,i)=>v-lo[i])}
  }
  // Receiver charts use the same UVs as the full-resolution Cycles bake.
  // The worker retains one static visibility graph across emitter edits.
  const {surfaces,area=[],sun}=config,side=surfaces.side;
  const page=side*side,total=page+(surfaces.aux?page/4:0);
  const owner=new Int32Array(total).fill(-1),rest=new Float32Array(total*6);
  const rho=new Float32Array(total*3),baked=new Float32Array(total*3);
  function unpack(s,start,length){
    if(!s)return;
    const data=atob(s),byte=i=>data.charCodeAt(i),word=i=>byte(i)+256*byte(i+1);
    const n=(data.length-2*length)/14;
    let j=0;
    for(let t=0;t<length;t++){
      const id=word(t*2)-1;
      if(id<0)continue;
      const i=start+t;owner[i]=id;
      const a=2*length+6*n+2*j;
      let u=byte(a)/127.5-1,v=byte(a+1)/127.5-1,w=1-Math.abs(u)-Math.abs(v);
      if(w<0){const b=u;u=Math.sign(u)*(1-Math.abs(v));v=Math.sign(v)*(1-Math.abs(b))}
      const l=1/Math.hypot(u,v,w);
      rest[6*i+3]=u*l;rest[6*i+4]=v*l;rest[6*i+5]=w*l;
      for(let k=0;k<3;k++){
        rest[i*6+k]=word(length*2+j*6+k*2)*dim[k]/65535;
        rho[i*3+k]=(byte(length*2+n*8+j*3+k)/255)**2;
        baked[i*3+k]=(2**(byte(length*2+n*11+j*3+k)/25.5)-1)/32
      }
      j++
    }
    if(j!==n)throw Error('Invalid surface cache')
  }
  unpack(surfaces.main,0,page);unpack(surfaces.aux,page,page/4);
  const stride=4,W=Math.ceil(X/stride),H=Math.ceil(Y/stride),D=Math.ceil(Z/stride);
  const samples=32;
  // Conservative empty-space skipping. The EDT is rounded to 1/8 block.
  // Subtract the rounding bound and both block radii before skipping samples.
  const shape=dim.map(n=>Math.ceil(n/2)),[A,B,C]=shape;
  function clearance(g){
    const packed=new Uint8Array(A*B*C);
    for(let z=0,j=0;z<Z;z++)for(let y=0;y<Y;y++){
      const row=((z>>1)*B+(y>>1))*A;
      for(let x=0;x<X;x++,j++)if(g[j])packed[row+(x>>1)]=1
    }
    const dist=field(packed,[0,0,0],shape,shape);
    for(let j=0;j<dist.length;j++)dist[j]=Math.max(1,Math.ceil(((dist[j]-.5)*.25-3.465)/.82));
    return dist
  }
  function trace(g,x,y,z,u,v,w,end,fine=false){
    const skip=g.skip,step=fine ? .41 : .82;
    for(let s=fine ? .3 : .6;s<end;){
      const a=x+u*s,b=y+v*s,c=z+w*s;
      if(a<0||b<0||c<0||a>=X||b>=Y||c>=Z)break;
      const n=skip[((c>>1)*B+(b>>1))*A+(a>>1)];
      if(n>1){s+=n*.82;continue}
      const mask=g[((c|0)*Y+(b|0))*X+(a|0)];
      if(mask&&(!fine||(mask&(1<<(((2*a)&1)|(((2*b)&1)<<1)|(((2*c)&1)<<2))))))
        return ((c>>2)*H+(b>>2))*W+(a>>2);
      s+=step
    }
    return -1
  }
  // Precompute the deterministic cosine quadrature once per worker.
  const kernel=Array.from({length:samples},(_,t)=>{
    const f=(t+.5)/samples,s=Math.sqrt(f),angle=2.39996322973*t;
    return {U:s*Math.cos(angle),V:s*Math.sin(angle),N:Math.sqrt(1-f)}
  });
  function graph(grid,edits,region){
    grid.skip=clearance(grid);
    const ref=edits.length?original:null,remap=ref?new Int32Array(ref.patches.length).fill(-1):null;
    const lo=region?.low?.slice()||dim.slice(),hi=region?.high?.slice()||[0,0,0];
    // Include changed receivers even when two meshes share occupied voxels.
    function include(data,i){
      for(let k=0;k<3;k++){
        lo[k]=Math.min(lo[k],data[i+k]);hi[k]=Math.max(hi[k],data[i+k])
      }
    }
    const pos=edits.length?rest.slice():rest,changes=new Map(edits);
    const head=new Int32Array(W*H*D).fill(-1),ids=new Int32Array(total).fill(-1),patches=[];
    // Aggregate samples by cell, surface orientation and drawable.
    for(let i=0;i<total;i++){
      const id=owner[i];if(id<0)continue;
      const q=changes.get(id),j=i*6;
      if(q){
        include(rest,j);if(q.hidden)continue;
        const m=q.matrix,n=q.normal||m;
        const x=rest[j]*cell+origin[0]-q.pivot[0],y=rest[j+1]*cell+origin[1]-q.pivot[1],z=rest[j+2]*cell+origin[2]-q.pivot[2];
        for(let k=0;k<3;k++){
          pos[j+k]=(q.p[k]-origin[k]+m[k]*x+m[k+3]*y+m[k+6]*z)/cell;
          pos[j+k+3]=n[k]*rest[j+3]+n[k+3]*rest[j+4]+n[k+6]*rest[j+5]
        }
        include(pos,j);
        const scale=1/Math.hypot(pos[j+3],pos[j+4],pos[j+5]);
        for(let k=3;k<6;k++)pos[j+k]*=scale
      }
      const x=pos[j],y=pos[j+1],z=pos[j+2];
      const a=pos[j+3],b=pos[j+4],c=pos[j+5];
      const key=(((z/stride)|0)*H+((y/stride)|0))*W+((x/stride)|0);
      if(x<0||y<0||z<0||x>=X||y>=Y||z>=Z)continue;
      let p=head[key];
      while(p>=0){
        const h=patches[p];
        if(h.id===id&&a*h.a+b*h.b+c*h.c>.80)break;
        p=h.next
      }
      if(p<0){
        p=patches.length;
        const source=ref&&!q?ref.ids[i]:-1;
        if(source>=0)remap[source]=p;
        patches.push({id,a,b,c,source,next:head[key],x:0,y:0,z:0,u:0,v:0,w:0,count:0});head[key]=p
      }
      ids[i]=p;
      const h=patches[p];h.count++;h.x+=x;h.y+=y;h.z+=z;h.u+=a;h.v+=b;h.w+=c
    }
    // All hits are assigned at cell resolution. Enclose the changed cells,
    // including their full footprint, in a conservative sphere.
    const center=lo.map((v,j)=>(v+hi[j])*.5);
    const radius=Math.hypot(...hi.map((v,j)=>(v-lo[j])*.5+stride));
    const [cx,cy,cz]=center,r2=radius*radius;
    const L=patches.length,links=new Int32Array(L*samples).fill(-1);
    for(let i=0;i<L;i++){
      const h=patches[i],len=Math.hypot(h.u,h.v,h.w);
      const a=h.u/=len,b=h.v/=len,c=h.w/=len;
      h.x/=h.count;h.y/=h.count;h.z/=h.count;
    }
    // Normalise every candidate before scoring hits, including later entries.
    for(let i=0;i<L;i++){
      const h=patches[i],a=h.u,b=h.v,c=h.w;
      const x=h.x+1.55*a,y=h.y+1.55*b,z=h.z+1.55*c;
      const X0=cx-x,Y0=cy-y,Z0=cz-z;
      const clearance=X0*X0+Y0*Y0+Z0*Z0-r2;
      const m=Math.hypot(a,b),tx=m>.0001?-b/m:1,ty=m>.0001?a/m:0;
      for(let t=0;t<samples;t++){
        const {U,V,N}=kernel[t];
        const dx=tx*U-ty*c*V+a*N,dy=ty*U+tx*c*V+b*N,dz=(a*ty-b*tx)*V+c*N;
        if(h.source>=0&&clearance>0){
          const distance=X0*dx+Y0*dy+Z0*dz;
          if(distance<=0||distance*distance<clearance){
            const hit=ref.links[h.source*samples+t];
            if(hit>=0)links[i*samples+t]=remap[hit];
            continue
          }
        }
        const hit=trace(grid,x,y,z,dx,dy,dz,Math.max(X,Y,Z)*1.75);
        if(hit<0)continue;
        let best=.025;
        for(let j=head[hit];j>=0;j=patches[j].next){
          const p=patches[j],v=-(p.u*dx+p.v*dy+p.w*dz);
          if(j!==i&&v>best){links[i*samples+t]=j;best=v}
        }
      }
    }
    // Reconstruct a continuous solution on each surface. A nearby patch on the
    // other side of a wall or on another draw must never enter the stencil.
    const neighbors=new Int32Array(total*8).fill(-1),weights=new Float32Array(total*8);
    for(let i=0;i<total;i++){
      const id=ids[i];if(id<0)continue;
      const j=6*i,x=pos[j],y=pos[j+1],z=pos[j+2],a=pos[j+3],b=pos[j+4],c=pos[j+5];
      const X=x/stride-.5,Y=y/stride-.5,Z=z/stride-.5;
      let sum=0;
      for(let k=0;k<8;k++){
        const u=Math.floor(X)+(k&1),v=Math.floor(Y)+((k>>1)&1),w=Math.floor(Z)+(k>>2);
        if(u<0||u>=W||v<0||v>=H||w<0||w>=D)continue;
        const weight=(1-Math.abs(u-X))*(1-Math.abs(v-Y))*(1-Math.abs(w-Z));
        let best=0;
        for(let l=head[(w*H+v)*W+u];l>=0;l=patches[l].next){
          const h=patches[l];
          if(h.id!==owner[i])continue;
          const cosine=a*h.u+b*h.v+c*h.w;
          if(cosine<.68)continue;
          const d=(x-h.x)*a+(y-h.y)*b+(z-h.z)*c;
          const score=cosine**4/(1+d*d);
          if(score>best){neighbors[i*8+k]=l;best=score}
        }
        weights[i*8+k]=best*weight;sum+=best*weight
      }
      if(sum<1e-7){neighbors[i*8]=id;weights[i*8]=sum=1}
      for(let k=0;k<8;k++)weights[i*8+k]/=sum
    }
    return {ids,patches,links,grid,pos,neighbors,weights,center,radius}
  }
  function interpolate(G,values){
    const {neighbors,weights}=G,out=new Float32Array(3*total);
    for(let i=0;i<total;i++){
      let r=0,g=0,b=0;
      for(let j=i*8;j<i*8+8;j++){
        const p=neighbors[j]*3;
        if(p<0)continue;
        const f=weights[j];
        r+=f*values[p];g+=f*values[p+1];b+=f*values[p+2]
      }
      out[i*3]=r;out[i*3+1]=g;out[i*3+2]=b
    }
    return out
  }
  // Integrate each rectangular light with stratified samples in emitter space.
  // Equal colour/power changes use the same visibility paths on both sides.
  function direct(G,rows,N=rows.length>4?2:4,cacheStatic=false){
    // A segment to the emitter centre, widened by its circumradius, encloses
    // the full sample fan. Reuse the old integral only for disjoint fans.
    const reuse=cacheStatic&&G!==original;
    const [cx,cy,cz]=G.center;
    if(cacheStatic&&!reuse)G.forms=new Map();
    const {grid,patches}=G,out=new Float32Array(3*patches.length);
    for(const {q,sign} of rows){
      const u=q.u,v=q.v,n=q.normal;
      const flux=(q.gain??1)*sign*4*Math.hypot(...u)*Math.hypot(...v)/Math.PI;
      if(!flux)continue;
      const px=(q.p[0]-origin[0])/cell,py=(q.p[1]-origin[1])/cell,pz=(q.p[2]-origin[2])/cell;
      const points=[];
      for(let j=0;j<N;j++)for(let k=0;k<N;k++){
        const h=((j+.5)*2/N-1)/cell,l=((k+.5)*2/N-1)/cell;
        points.push([px+u[0]*h+v[0]*l,py+u[1]*h+v[1]*l,pz+u[2]*h+v[2]*l])
      }
      const factor=flux/(N*N*cell*cell);
      const bound=G.radius+Math.hypot(...u,...v)/cell;
      const forms=cacheStatic?(reuse?original.forms.get(q):new Float64Array(patches.length)):null;
      if(cacheStatic&&!reuse)G.forms.set(q,forms);
      for(let i=0;i<patches.length;i++){
        const p=patches[i],x=p.x,y=p.y,z=p.z,a=p.u,b=p.v,c=p.w;
        const facing=(x-px)*n[0]+(y-py)*n[1]+(z-pz)*n[2];
        if(facing<=0)continue;
        const ox=x+.52*a,oy=y+.52*b,oz=z+.52*c;
        if(reuse&&p.source>=0){
          const xx=cx-ox,yy=cy-oy,zz=cz-oz,rx=px-ox,ry=py-oy,rz=pz-oz;
          const d=Math.max(0,Math.min(1,(xx*rx+yy*ry+zz*rz)/Math.max(1e-9,rx*rx+ry*ry+rz*rz)));
          if((xx-d*rx)**2+(yy-d*ry)**2+(zz-d*rz)**2>bound*bound){
            const energy=forms[p.source];
            for(let k=0;k<3;k++)out[3*i+k]+=energy*q.radiance[k];
            continue
          }
        }
        let form=0;
        for(let j=0;j<points.length;j++){
          const t=points[j],dx=t[0]-x,dy=t[1]-y,dz=t[2]-z;
          const receiver=dx*a+dy*b+dz*c;
          if(receiver<=0)continue;
          const d2=dx*dx+dy*dy+dz*dz;
          // Bias only the ray origin. Keep the endpoint on the emitter.
          const hx=t[0]-ox,hy=t[1]-oy,hz=t[2]-oz,d=Math.sqrt(hx*hx+hy*hy+hz*hz);
          if(d>.05&&trace(grid,ox,oy,oz,hx/d,hy/d,hz/d,d-.05,true)>=0)continue;
          form+=receiver*facing/(d2*(d2+Math.abs(factor)*.35))
        }
        const energy=Math.min(Math.abs(factor)*form,q.gain??1)*sign;
        if(cacheStatic&&!reuse)forms[i]=energy;
        for(let k=0;k<3;k++)out[3*i+k]+=energy*q.radiance[k]
      }
    }
    return interpolate(G,out)
  }
  // T maps irradiance to the next diffuse bounce. Cosine sampling contributes
  // 1/N per first hit. Missing rays escape and never redistribute their energy.
  function gather(G,input){
    const {patches,links,ids}=G,exit=new Float32Array(3*patches.length);
    for(let i=0;i<total;i++){
      const p=ids[i];if(p<0)continue;
      for(let k=0;k<3;k++)exit[3*p+k]+=rho[3*i+k]*input[3*i+k]
    }
    for(let j=0;j<patches.length;j++){
      const scale=1/(samples*patches[j].count);
      for(let k=0;k<3;k++)exit[3*j+k]*=scale
    }
    const E=new Float32Array(exit.length);
    for(let j=0;j<links.length;j++){
      const p=links[j];if(p<0)continue;
      const t=(j/samples)|0;
      for(let k=0;k<3;k++)E[3*t+k]+=exit[3*p+k]
    }
    return interpolate(G,E)
  }
  let original,staticDirect,staticGI,staticSolar,geometry,previous='',region;
  function solve(edits,lights){
    if(!original)original=graph(base,[]);
    const key=JSON.stringify(edits);
    if(key!==previous){
      region=move(edits);
      geometry=edits.length?graph(region.grid,edits,region):original;previous=key
    }
    const {grid,patch,lo,size}=region,{ids,pos}=geometry;
    const result={patch:patch?.slice(),lo,size};
    if(!edits.length&&!lights.length)return result;
    const old=original.ids;
    const attenuation=new Float32Array(total);
    const D=new Float32Array(total*3),I=new Float32Array(total*3),visibility=new Float32Array(total);
    let current,baseLights;
    if(edits.length){
      baseLights=area.map(q=>({q,sign:1}));
      if(!staticDirect)staticDirect=direct(original,baseLights,undefined,true);
      if(!staticGI)staticGI=gather(original,baked);
      current=geometry.originalLight??=direct(geometry,baseLights,undefined,true)
    }
    // Linear in emitted radiance. Coalesce power and colour edits, cache
    // responses at unchanged poses, and use exactly the same quadrature when
    // both a mesh and the light move.
    const delta=new Float32Array(total*3);
    const groups=new Map();
    for(const {q,sign} of lights){
      const key=JSON.stringify([q.p,q.u,q.v,q.normal]);
      if(!groups.has(key))groups.set(key,{q,power:[0,0,0]});
      const {power}=groups.get(key);
      for(let k=0;k<3;k++)power[k]+=sign*(q.gain??1)*q.radiance[k]
    }
    const cache=geometry.responses??=new Map();
    for(const [key,{q,power}] of groups){
      if(!power.some(x=>x))continue;
      if(!cache.has(key)){
        const unit={...q,gain:1,radiance:[1,1,1]};
        const weights=direct(geometry,[{q:unit,sign:1}],edits.length&&area.length>4?2:4);
        if(cache.size===4)cache.delete(cache.keys().next().value);
        cache.set(key,weights.filter((_,i)=>i%3===0))
      }
      const f=cache.get(key);
      for(let i=0;i<total;i++)for(let k=0;k<3;k++)delta[3*i+k]+=f[i]*power[k]
    }
    const editsByDraw=new Map(edits);
    const solar=edits.length&&sun&&sun.energy.some(x=>x>0);
    // A caster edit only affects a solar ray that crosses its swept bounds.
    if(solar&&!staticSolar)staticSolar=new Int8Array(total).fill(-1);
    const [cx,cy,cz]=geometry.center,radius2=(geometry.radius+1)**2;
    function disk(g,p,j){
      const [a,b,c]=sun.L,x=p[j+3],y=p[j+4],z=p[j+5];
      return trace(g,p[j]+.52*x,p[j+1]+.52*y,p[j+2]+.52*z,a,b,c,Math.max(X,Y,Z)*1.75,true)<0?1:0
    }
    for(let i=0;i<total;i++){
      const b=ids[i],a=old[i];if(b<0||a<0)continue;
      let sunDiff=0;
      if(solar){
        const j=i*6,[x,y,z]=sun.L;
        const before=rest[j+3]*x+rest[j+4]*y+rest[j+5]*z,after=pos[j+3]*x+pos[j+4]*y+pos[j+5]*z;
        if(before>0||after>0){
          const same=!editsByDraw.has(owner[i]);
          const dx=cx-rest[j],dy=cy-rest[j+1],dz=cz-rest[j+2];
          const t=Math.max(0,dx*x+dy*y+dz*z);
          if(!same||dx*dx+dy*dy+dz*dz-t*t<=radius2){
            const v=staticSolar[i]<0?(staticSolar[i]=disk(base,rest,j)):staticSolar[i];
            const w=disk(grid,pos,j);
            visibility[i]=w-v;sunDiff=(w*Math.max(0,after)-v*Math.max(0,before))/Math.PI;
            if(sunDiff<0){
              const e=-sunDiff*sun.energy[1],diffuse=staticGI[3*i+1]+staticDirect[3*i+1];
              attenuation[i]=e/Math.max(.0001,baked[3*i+1],e+diffuse)
            }
          }
        }
      }
      for(let k=0;k<3;k++)D[3*i+k]=delta[3*i+k]+(current?current[3*i+k]-staticDirect[3*i+k]:0)+(solar?sunDiff*sun.energy[k]:0)
    }
    // ΔI = (Tnew − Told) E_bake + Tnew (ΔD + ΔI).
    // Re-evaluate occluded paths even when the set of emitters is unchanged.
    const work=D.slice();
    // Visibility removal multiplies the original texel, so a filtered shadow
    // cannot subtract sunlight on the dark side of an existing penumbra.
    for(let i=0;i<total;i++)if(attenuation[i]){
      for(let k=0;k<3;k++){
        const j=3*i+k;
        D[j]=delta[j]+current[j]-staticDirect[j];
        work[j]=D[j]-baked[j]*attenuation[i]
      }
    }
    if(edits.length){
      const now=gather(geometry,baked);
      for(let i=0;i<total;i++)if(ids[i]>=0&&old[i]>=0)for(let k=0;k<3;k++){
        const v=now[3*i+k]-staticGI[3*i+k];I[3*i+k]=v;work[3*i+k]+=v
      }
    }
    for(let bounce=0;bounce<3;bounce++){
      const step=gather(geometry,work);
      for(let i=0;i<total;i++)if(ids[i]>=0)for(let k=0;k<3;k++){
        const x=step[3*i+k];I[3*i+k]+=x;work[3*i+k]=x
      }
    }
    // Linear RGB differences stay signed across zero. The worker transfers
    // ownership of this buffer once. WebGL stores it in filterable RGBA16F.
    const pixels=new Float32Array(4*4*page);
    function write(start,width,layer){
      const end=start+width*width,sums=new Float64Array(8);
      for(let i=start;i<end;i++){
        const x=(i-start)%width,y=((i-start)/width)|0,j=4*(layer*page+y*side+x);
        sums.fill(0);let count=0;
        for(let b=-1;b<=1;b++)for(let a=-1;a<=1;a++){
          const t=i+b*width+a;
          if(x+a<0||x+a>=width||t<start||t>=end||ids[t]<0)continue;
          let w=a||b?1:3;
          if(ids[i]>=0&&i!==t){
            if(owner[t]!==owner[i])continue;
            const r=6*i,s=6*t,dist=(pos[r]-pos[s])**2+(pos[r+1]-pos[s+1])**2+(pos[r+2]-pos[s+2])**2;
            w*=Math.max(0,pos[r+3]*pos[s+3]+pos[r+4]*pos[s+4]+pos[r+5]*pos[s+5])/(1+dist*.06)
          }
          for(let k=0;k<3;k++){sums[k]+=D[3*t+k]*w;sums[3+k]+=I[3*t+k]*w}
          sums[6]+=visibility[t]*w;sums[7]+=attenuation[t]*w;count+=w
        }
        if(!count)continue;
        for(let k=0;k<3;k++){
          pixels[j+k]=sums[k]/count;pixels[j+4*page+k]=sums[3+k]/count
        }
        pixels[j+3]=sums[6]/count;
        pixels[j+4*page+3]=sums[7]/count
      }
    }
    write(0,side,0);if(surfaces.aux)write(page,side/2,2);
    return {...result,linear:true,rgb:pixels,shape:[side,side,4]}
  }
  return ({edits,lights})=>solve(edits,lights)
}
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

// Keep at most one running and one pending job. Only a complete current revision
// is installed, before any of its probes is captured.
function createTransport(gl,config,notify){
  let worker,latest=0,busy=false,queued=null,patch=null,bounce=null,failed=false;
  const tex=gl.TEXTURE_3D;
  function replace(old,unit,size,data,format,channels,type=gl.UNSIGNED_BYTE){
    if(!data){if(old)gl.deleteTexture(old.handle);return null}
    gl.activeTexture(gl.TEXTURE0+unit);
    const handle=old?.handle||gl.createTexture();
    gl.bindTexture(tex,handle);
    gl.texImage3D(tex,0,format,...size,0,channels,type,data);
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
  function start(prime){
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
        bounce=replace(bounce,13,r.shape,r.rgb,gl.RGBA16F,gl.RGBA,gl.FLOAT)
      }catch{return fail()}
      notify()
    };
    worker.postMessage({config,prime})
  }
  function warm(){
    if(worker||failed)return;
    try{start(true)}catch{fail()}
  }
  function schedule(edits,lights){
    const id=++latest;
    queued=null;
    if(!edits.length&&!lights.length){clear();notify();return}
    if(failed)return;
    try{
      if(!worker)start(false);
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
  return {bind,schedule,warm,active:()=>!!(patch||bounce),pending:()=>busy,status:()=>failed?'Prévia parcial · cálculo local indisponível':busy?'A atualizar a iluminação local…':
    [patch?'Oclusão '+patch.size.join('×'):'',bounce?'3 ressaltos difusos':''].filter(Boolean).join(' · ')}
}
