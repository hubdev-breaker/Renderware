import {clamp} from '../contracts/math.mjs';
import {createMotion} from './motion.mjs';
import {projectionFor} from '../runtime/camera.mjs';

export function setupNavigation({el,canvas,views,navigation,invalidate,studying,dragging}){
  const {move,tourAt,route}=createMotion(navigation);
  let lens=[],walk=0,free=false,gate;
  function projection(){
    gate=projectionFor(canvas.width,canvas.height,lens,walk,studying());invalidate()
  }
  let p={},t=null,drag=null,joy=null,lateral=0,longitudinal=0;
  let keys=new Set();
  function auto(value){
    t=value;
    el('tour').textContent=t===null?'▶ Percurso':'Ⅱ Parar';
    el('tour').classList.toggle('active',t!==null)
  }
  function tour(){
    if(route.length<2)return;
    if(t===null){lens=[];walk=1;free=true;projection()}
    auto(t===null?0:null)
  }
  function place(key){
    const [x,y,z,a,b,...optics]=views[key].pose;
    el("views").value=key;p={x,y,z,a,b};lens=optics;walk=0;free=false;auto(null);projection()
  }
  function reset(){place(0)}
  views.forEach((v,i)=>el('views').add(new Option(v.label,i)));
  el('views').onchange=e=>{place(+e.target.value);e.target.blur()};
  el('views').hidden=views.length<2;
  el('tour').hidden=route.length<2;
  el('tour').onclick=tour;el('reset').onclick=reset;
  reset();
  function keydown(e){
    if(e.repeat)return;
    if(!/^(Key[WASDQETR]|Arrow(Left|Right|Up|Down)|ShiftLeft)$/.test(e.code))return;
    keys.add(e.code);
    if(e.code==='KeyT')tour();else if(e.code==='KeyR')reset();else auto(null);
  };
  globalThis.onkeyup=e=>keys.delete(e.code);
  canvas.onpointerdown=e=>{
    if(drag||dragging())return;
    auto(null);canvas.setPointerCapture(e.pointerId);drag={id:e.pointerId,x:e.clientX,y:e.clientY}
  };
  canvas.onpointermove=e=>{
    if(drag&&drag.id===e.pointerId&&!dragging()){
      invalidate();free=true;
      const s=3/Math.max(innerWidth,innerHeight);
      p.a+=(e.clientX-drag.x)*s;p.b=clamp(p.b-(e.clientY-drag.y)*s,-1.569,1.569);
      drag.x=e.clientX;drag.y=e.clientY
    }
  };
  canvas.onlostpointercapture=()=>drag=null;
  const pad=el('pad'),stick=el('stick');
  pad.onpointerdown=e=>{
    if(joy!==null)return;
    auto(null);joy=e.pointerId;pad.setPointerCapture(joy);pad.onpointermove(e)
  };
  pad.onpointermove=e=>{
    if(joy!==e.pointerId)return;
    const box=pad.getBoundingClientRect(),x=e.clientX-box.left-box.width/2,y=e.clientY-box.top-box.height/2;
    const radius=box.width/2-22;
    const div=Math.max(radius,Math.hypot(x,y));lateral=x/div;longitudinal=-y/div;
    stick.style.transform='translate('+lateral*radius+'px,'+(-longitudinal*radius)+'px)'
  };
  pad.onlostpointercapture=()=>{joy=null;lateral=longitudinal=0;stick.style.transform=''};
  for(const [id,key] of [['up','KeyE'],['down','KeyQ']]){
    el(id).onpointerdown=e=>{auto(null);el(id).setPointerCapture(e.pointerId);keys.add(key)};
    el(id).onlostpointercapture=()=>keys.delete(key)
  }
  globalThis.onblur=()=>{keys.clear();drag=null;pad.onlostpointercapture()};
  const has=k=>Number(keys.has(k));
  function step(dt){
    if(t!==null){
      invalidate();t+=dt;p=tourAt(t);if(t>=route[route.length-1][0])auto(null)
    }else if(!studying()&&!dragging()&&(keys.size||lateral||longitudinal||(free&&walk<1))){
      invalidate();
      p.a+=(has('ArrowRight')-has('ArrowLeft'))*dt*1.77;
      p.b=clamp(p.b+(has('ArrowUp')-has('ArrowDown'))*dt*1.35,-1.569,1.569);
      let x=has('KeyD')-has('KeyA')+lateral,y=has('KeyW')-has('KeyS')+longitudinal;
      if(x||y||['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','KeyQ','KeyE'].some(has))free=true;
      if(free&&walk<1){walk=Math.min(1,walk+dt*2.6);projection()}
      const step=dt*(has('ShiftLeft')?3:1.46)/Math.max(1,Math.hypot(x,y));
      move(p,(x*Math.cos(p.a)+y*Math.sin(p.a))*step,(y*Math.cos(p.a)-x*Math.sin(p.a))*step,dt*(has('KeyE')-has('KeyQ')))
    }
  }
  function stop(){auto(null);keys.clear();drag=null;pad.onlostpointercapture()}
  function aim(point){
      const dx=point[0]-p.x,dy=point[1]-p.y;
      p.a=Math.atan2(dx,dy);p.b=Math.atan2(point[2]-p.z,Math.hypot(dx,dy));
      lens=[];walk=1;free=true;projection()
  }
  // Transient state for a user-requested antialias context restart.
  function saveView(){return {index:+el('views').value,p:{...p},lens:[...lens],walk,free}}
  function restoreView(saved){
    if(!saved||!views[saved.index]||!saved.p||!Array.isArray(saved.lens)||
       ![saved.walk,...saved.lens,...['x','y','z','a','b'].map(k=>saved.p[k])].every(Number.isFinite))return;
    place(saved.index);p=saved.p;lens=saved.lens;walk=saved.walk;free=!!saved.free;projection()
  }
  return {saveView,restoreView,step,place,aim,stop,projection,keydown,pad,looking:()=>!!drag,clear:()=>{keys.clear();pad.onlostpointercapture()},
    pose:()=>p,gate:()=>gate,camera:()=>({p:{...p},scale:gate.gateScale.slice(),shift:gate.gateShift.slice()})}
}
