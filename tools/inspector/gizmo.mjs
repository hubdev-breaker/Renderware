import {clamp,add,mul,sub,dot,unit,norm,transformMath} from '../../contracts/math.mjs';

const math=transformMath();
// Project a world direction using the derivative of the actual perspective divide.
function direction(cam,pos,axis,width,height){
  const {eye,R,U,F,scale}=cam;
  const d=sub(pos,eye);
  const depth=dot(d,F),z=Math.max(.1,depth);
  const derivative=(b,w)=>(dot(axis,b)-(depth>.1?dot(d,b)/z:0)*dot(axis,F))*w/(2*z);
  const a=[derivative(R,width*scale[0]),derivative(U,-height*scale[1])];
  const pixels=width*scale[0]/(2*z);
  if(norm(a)<.12*pixels){
    // View-aligned axes need a separate handle. Up/right moves into the view.
    return mul([.7071,-.7071],pixels*(dot(axis,F)<0?-1:1))
  }
  return a
}

// Pure projection and SVG layout. Hit targets are expressed in screen space.
export function layout({q,tab,mode,volume,axis:activeAxis,cam,folded,colors,dimensions,width,height}){
  const middle=()=>[width*.5,height*.5];
  let handles=[],origin=[0,0],title='';
    const probe=tab==='probes',obj=tab==='assets',ink=probe?'#82ffdf':obj?'#d6fff1':'#ffda8e';
    const {project,R,U}=cam;
    let svg='';
    const line=(p,b,color,attr='')=>{
      if(!p||!b)return;
      svg+='<line x1="'+p[0]+'" y1="'+p[1]+'" x2="'+b[0]+'" y2="'+b[1]+'" stroke="'+color+'" '+attr+'/>'
    };
    const path=(points,color,attr='')=>{
      let d='',start=true;
      for(const p of points){
        if(!p){start=true;continue}
        d+=(start?'M':'L')+p[0].toFixed(1)+' '+p[1].toFixed(1);start=false
      }
      if(d)svg+='<path d="'+d+'" fill="none" stroke="'+color+'" '+attr+'/>'
    };
    const box=(pts,color)=>{
      pts.forEach((x,i)=>{for(let j=1;j<=4;j*=2)if(!(i&j))line(x,pts[i+j],color,'stroke-dasharray="4 5"')})
    };
    if(q&&probe&&volume){
      for(let j=0;j<3;j++){
        const points=[];
        for(let k=0;k<=64;k++){
          const v=q.p.slice(),a=k*Math.PI/32;
          v[j]+=q.radius*Math.cos(a);v[(j+1)%3]+=q.radius*Math.sin(a);
          points.push(project(v))
        }
        path(points,'#83ffdcad')
      }
      box(Array.from({length:8},(_,k)=>project(q.p.map((x,j)=>(k&(1<<j)?q.hi:q.lo)[j]))),'#d3fff489')
    }
    if(q&&q.u){
      const points=[[-1,-1],[-1,1],[1,1],[1,-1],[-1,-1]].map(([a,b])=>project(add(add(q.p,mul(q.u,a)),mul(q.v,b))));
      path(points,ink,'stroke-width="2"');
      const tip=project(add(q.p,mul(q.normal,.75)));
      line(project(q.p),tip,ink,'stroke-width="2.5" stroke-dasharray="6 4"');
      if(tip)svg+='<circle cx="'+tip[0]+'" cy="'+tip[1]+'" r="5" fill="'+ink+'"/>'
    }
    if(q&&!q.hidden){
      const projected=project(q.p);
      const p=projected||[...middle(),Math.max(.25,norm(sub(q.p,cam.eye)))];
      title=projected?'Apontar a câmara':'Centro fora da vista · centrar';
      const landscape=height<=550&&width>520,narrow=!landscape&&width<=760;
      const span=Math.min(84,Math.max(49,height*.115),width*.20);
      const margin=span+20;
      const right=width-(narrow?6:landscape?(folded?6:277):Math.min(342,width*.42));
      const bottom=height-(narrow?(folded?75:height*.425):12);
      const top=width<=1120?117:73;
      // Proxy a pivot covered by the tools, with a leader to the true location.
      const fit=(v,a,b)=>a<b?clamp(v,a,b):(a+b)*.5;
      origin=[fit(p[0],margin,right-margin),fit(p[1],top+margin,bottom-margin)];
      const [x,y]=origin;
      if(!projected)svg+='<text x="'+x+'" y="'+(y+span+14)+'" text-anchor="middle" fill="'+ink+'" stroke="#001511" stroke-width="3" paint-order="stroke" font-size="11">Centro fora da vista</text>';
      if(norm(sub(origin,p.slice(0,2)))>2)line(origin,p,ink,'stroke-dasharray="2 5"');
      const local=mode===2&&!probe?math.basis(q):math.axes;
      const n=mode===2?dimensions:3;
      handles=[];let tips='',previous=[];
      for(let i=0;i<n;i++){
        const c=activeAxis===i?'#fff':colors[i],axis=local[i];
        let end,dir;
        if(mode===1){
          const projectAxis=b=>[dot(b,R),-dot(b,U)];
          const a=projectAxis(local[(i+1)%3]),b=projectAxis(local[(i+2)%3]);
          // A nearly edge-on circle keeps a small minor axis as a touch target.
          const det=a[0]*b[1]-a[1]*b[0];
          if(Math.abs(det)<.21){
            const f=(det<0?-.21:.21)-det;
            if(norm(a)>=norm(b)){b[0]-=a[1]*f/dot(a,a);b[1]+=a[0]*f/dot(a,a)}
            else{a[0]+=b[1]*f/dot(b,b);a[1]-=b[0]*f/dot(b,b)}
          }
          const ring=[],size=span*(.86+i*.08);
          for(let j=0;j<=72;j++){
            const t=j*Math.PI/36;
            ring.push(add(origin,mul(add(mul(a,Math.cos(t)),mul(b,Math.sin(t))),size)))
          }
          path(ring,'#041314a8','stroke-width="5"');path(ring,c,'stroke-width="2.5"');
          path(ring,'transparent','stroke-width="16" data-axis="'+i+'" style="pointer-events:stroke"');
          const quality=v=>Math.min(norm(sub(v,origin)),...previous.map(t=>norm(sub(t,v))));
          end=ring.reduce((best,z)=>quality(z)>quality(best)?z:best);
          handles.push({a,b,origin})
        }else{
          const vector=direction(cam,projected?q.p:add(cam.eye,mul(cam.F,p[2])),axis,width,height);
          dir=probe&&mode===2?[1,0]:unit(vector);
          if(previous.some(z=>dot(unit(sub(z,origin)),dir)>.91))dir=mul(dir,-1);
          end=add(origin,mul(dir,span));handles.push({vector,dir});
          line(origin,end,'#041314b8','stroke-width="6"');line(origin,end,c,'stroke-width="3"');
          line(origin,end,'transparent','stroke-width="17" data-axis="'+i+'"')
        }
        previous.push(end);
        const square=mode===2;
        const shape=square?'<rect x="-12" y="-12" width="24" height="24" rx="4"/>':'<circle r="12.5"/>';
        const caption=square&&probe?'R':square&&q.u?'LA'[i]:'XYZ'[i];
        tips+='<g data-axis="'+i+'" transform="translate('+end.join(' ')+')"><circle r="20" fill="transparent"/><g fill="'+c+'" stroke="#081614">'+shape+'</g><text y="4" font-size="12" font-weight="bold" text-anchor="middle">'+caption+'</text></g>'
      }
      svg+=tips;
      if(mode!==1){
        svg+='<g transform="translate('+x+' '+y+')" data-axis="3"><circle r="19" fill="transparent"/><rect x="-10" y="-10" width="20" height="20" rx="5" fill="#102a29" stroke="'+ink+'" stroke-width="2"/><path d="M-5 0H5 M0 -5V5" stroke="'+ink+'"/></g>'
      }
    }
  return {handles,svg,title}
}
