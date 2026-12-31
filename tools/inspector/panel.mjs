import {clamp,sub,add,mul,dot,norm,transformMath} from '../../contracts/math.mjs';
import {layout} from './gizmo.mjs';
import {showMaterials} from './materials.mjs';

// Presentation only. The host passes immutable views, commands and camera actions.
export function createInspector(api){
  const {el,scene,cameraBusy,invalidate}=api,root=el('vision'),wire=el('wire');
  const {limit}=scene,math=transformMath(),json=JSON.stringify;
  const colors=['#ff957b','#97ff96','#77ccff'];
  const state=scene.snapshot;
  const press=(id,state)=>el(id).setAttribute('aria-pressed',String(state));
  let tab='assets',index=-1,slot=-1,pass=0,changing=false;
  let mode=0,edges=true,snap=false,lastWire='',sample='',due=0;
  let grab=null,sliding=null;
  const selected=()=>state()[tab]?.[index],open=()=>!root.hidden;
  const signal=s=>el('signal').textContent=s;
  function report(){
    const {state:phase,custom,captured,detail:work,remaining,modified}=api.status();
    const detail=work.failed?'Prévia parcial · cálculo local indisponível':work.pending?'A atualizar a iluminação local…':
      [work.patch?'Oclusão '+work.patch.join('×'):'',work.bounce?'3 ressaltos difusos':''].filter(Boolean).join(' · ');
    if(phase==='pending'||phase==='partial')signal(detail);
    else if(remaining)signal((pass===4||pass===5?'Recaptura ao voltar à cena':'Recaptura em curso')+'  ·  '+remaining);
    else if(modified)signal((phase==='active'?detail:phase==='preview'?'Prévia direta':'Pré-híbrida · GI fixa')+' · exporta para o bake final');
    else if(tab==='probes')signal(custom?'Campo editável  ·  '+captured+' capturas locais':'Grelha · '+api.profile()+' · editar ativa o campo por raio');
    else signal(scene.title+'   /   '+state().lights.length+' luzes   ·   '+state().probes.length+' sondas')
  }
  function history(){
    const {undo,redo}=scene.history();
    el('undoRig').disabled=!undo;el('redoRig').disabled=!redo
  }
  function restored(){
    for(const key in choices)if(!state()[key][choices[key]])choices[key]=-1;
    index=choices[tab];
    refresh()
  }
  function run(command){if(!grab&&!sliding){command();restored()}}
  el('undoRig').onclick=()=>run(scene.undo);
  el('redoRig').onclick=()=>run(scene.redo);
  el('resetRig').onclick=()=>run(scene.reset);
  el('saveRig').onclick=()=>{
    const blob=new Blob([JSON.stringify(scene.exportRig(),null,2)],{type:'application/json'});
    const a=document.createElement('a');a.href=URL.createObjectURL(blob);
    a.download=scene.title+'-visor.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
  };
  el('openRig').onclick=()=>el('loadRig').click();
  el('loadRig').onchange=async e=>{
    const file=e.target.files[0];e.target.value='';
    if(!file)return;
    try{
      if(file.size>scene.maxBytes)throw Error();
      scene.importRig(JSON.parse(await file.text()));restored()
    }catch{signal('Ficheiro inválido ou de outra cena.')}
  };
  const labels=['Cena','Albedo','Normais','Rugosidade','Direta','Indireta','Sondas','Só luz'];
  async function channel(i){
    if(changing||grab||sliding||!api.ready())return;
    changing=true;
    try{
      if(!await api.layer(i===4?'direct':i===5?'indirect':'total'))return;
      pass=i;
      if(i===6&&tab!=='probes'){tab='probes';mode=0;index=choices.probes;fold(false)}
      sample='';el('legend').hidden=pass!==6;
      for(let j=0;j<labels.length;j++)press('ch'+j,j===i);
      press('zone',pass===6);refresh();invalidate()
    }finally{changing=false}
  }
  for(const i of [0,7,4,5,1,2,3,6]){
    const name=labels[i];
    const b=document.createElement('button');b.id='ch'+i;b.textContent=name;
    b.onclick=()=>channel(i);el('channels').append(b)
  }
  function camera(){
    const {p,scale,shift}=api.camera(),s=Math.sin(p.a),c=Math.cos(p.a),v=Math.sin(p.b),h=Math.cos(p.b);
    const eye=[p.x,p.y,p.z],F=[s*h,c*h,v],R=[c,-s,0],U=[-s*v,-c*v,h];
    function project(pos){
      const d=sub(pos,eye),z=dot(d,F);
      if(z<.04)return null;
      return [(1+shift[0]+scale[0]*dot(d,R)/z)*innerWidth*.5,(1-shift[1]-scale[1]*dot(d,U)/z)*innerHeight*.5,z]
    }
    return {eye,F,R,U,project,scale,shift}
  }
  const choices={assets:-1,lights:-1,probes:-1};
  const list=el('vList');
  function fold(flag){document.body.classList.toggle('vFold',flag);el('vCard').classList.toggle('collapsed',flag);el('fold').textContent=flag?'⌃':'⌄'}
  el('fold').onclick=()=>fold(!el('vCard').classList.contains('collapsed'));
  function choose(i){
    if(grab||sliding)return;
    index=state()[tab][i]?i:-1;choices[tab]=index;slot=-1;sample='';
    fold(false);refresh();invalidate()
  }
  function activate(key){
    if(grab||changing||sliding)return;
    tab=key;mode=0;choose(choices[key]);
    if(key==='probes'&&pass!==6)return channel(6);
    if(pass===6&&key!=='probes')return channel(0)
  }
  for(const t of ['assets','lights','probes'])el(t+'Tab').onclick=()=>activate(t);
  list.onchange=()=>{choose(+list.value);list.blur()};
  el('clearChoice').onclick=()=>choose(-1);
  el('edges').onclick=()=>{edges=!edges;press('edges',edges);invalidate()};
  el('focus').onclick=()=>{if(selected())api.aim(selected().p)};
  function outlined(){return open()&&edges&&tab==='assets'&&!selected()?.hidden?index:-1}
  function material(){
    showMaterials({el,scene,index,selected:selected(),slot,choose:k=>{slot=k;material()}})
  }
  function refresh(){
    const obj=tab==='assets',probe=tab==='probes',q=selected();
    if(probe&&pass===6){
      el('share').textContent=q?'A medir…':'Seleciona uma sonda';
      el('dominant').textContent=el('contribution').textContent='';sample=''
    }
    for(const t of ['assets','lights','probes'])press(t+'Tab',t===tab);
    const rows=obj?scene.catalog:state()[tab],name=i=>obj?rows[i].label:(probe?'Sonda ':'Luz ')+String(i+1).padStart(2,'0');
    el('vLabel').textContent=(obj?'OBJETOS':probe?'CAPTURAS':'EMISSORES')+'   /   '+rows.length;
    el('vTitle').textContent=index>=0?name(index)+(q?.hidden?' · removido':''):obj?'Analisar superfície':'Sem seleção';
    el('materialPanel').hidden=!obj;el('rigPanel').hidden=obj;
    el('editFields').hidden=!q;el('focus').disabled=index<0;el('deleteRig').disabled=!q;
    list.replaceChildren();if(index<0)list.add(new Option('Selecionar…','-1'));
    rows.forEach((r,i)=>list.add(new Option(name(i),i)));list.value=index;
    el('add').textContent=probe?'+ Sonda':'+ Luz';el('add').disabled=rows.length>=limit;
    el('zone').hidden=el('capture').hidden=!probe;el('lightColor').hidden=probe;
    el('clearChoice').disabled=!q;el('edges').hidden=!obj;
    el('manipulate').hidden=!q||!!q.hidden;
    el('turn').hidden=probe;
    el('bounds').hidden=!probe||!q;
    if(obj)material();
    if(q&&!obj){
      el('vParam').textContent=probe?'Raio de influência':'Potência relativa';
      el('vRange').min=probe ? .25 : 0;el('vRange').max=probe?Math.min(100,Math.max(10,Math.ceil(q.radius*1.25))):6;
      el('vRange').value=probe?q.radius:q.gain;
      el('vValue').textContent=(probe?q.radius:q.gain).toFixed(2)+(probe?' m':' ×');
      if(!probe){
        const peak=Math.max(...q.radiance,.001);
        el('lightColor').value='#'+q.radiance.map(x=>Math.round(255*(x/peak)**(1/2.2)).toString(16).padStart(2,'0')).join('')
      }
    }
    fields();
    el('vCamera').value=api.viewIndex();history();report()
  }
  const modeKeys=['translate','turn','stretch'];
  function setMode(next){
    if(grab||next===1&&tab==='probes')return;
    mode=next;fields();invalidate()
  }
  modeKeys.forEach((key,i)=>el(key).onclick=()=>setMode(i));
  el('snap').onclick=()=>{snap=!snap;fields()};
  function values(q){
    if(!mode)return q.p;
    if(mode===1)return q.u?math.euler(math.basis(q)):q.rotation;
    return q.u?[norm(q.u)*2,norm(q.v)*2]:q.lo?[q.radius]:q.scale
  }
  function fields(){
    const q=selected();if(!q)return;
    const light=!!q.u,probe=!!q.lo;
    const units=mode===1?'°':mode===2&&!probe&&!light?'×':'m';
    const v=values(q);
    const names=mode===2?(probe?['Raio']:light?['Largura','Altura']:'XYZ'):'XYZ';
    modeKeys.forEach((key,i)=>press(key,i===mode));
    press('snap',snap);
    el('snap').lastChild.textContent=snap?['5 cm','15°',units==='m'?'5 cm':'0,1×'][mode]:'Livre';
    for(let i=0;i<3;i++){
      const a=el('axis'+i),l=el('coord'+i);
      l.hidden=i>=v.length;if(l.hidden)continue;
      el('unit'+i).textContent=names[i]+' · '+units;
      a.step=mode===1?1:.01;
      a.value=v[i].toFixed(mode===1?1:3)
    }
    if(probe){if(q.radius>+el('vRange').max)el('vRange').max=Math.ceil(q.radius);el('vRange').value=q.radius;el('vValue').textContent=q.radius.toFixed(2)+' m'}
    el('actionHint').textContent=mode===1?'Arrasta um anel para rodar no mundo.':mode===2?
      (probe?'Arrasta o quadrado para mudar o raio.':'Escala local · arrasta o centro para manter proporções.'):'Arrasta um eixo ou o centro para mover no plano da vista.'
  }
  function setValues(v){
    scene.preview(tab,index,['position','rotation','scale'][mode],v);
    fields()
  }
  function commit(){
    scene.commit();
    if(tab==='assets')material();
    report()
  }
  for(let i=0;i<3;i++){
    const l=document.createElement('label'),a=document.createElement('input'),u=document.createElement('span');
    l.id='coord'+i;u.id='unit'+i;l.style.color=colors[i];
    a.id='axis'+i;a.type='number';a.step='any';
    a.onchange=()=>{
      const q=selected();
      if(!q||!a.value||!Number.isFinite(+a.value)||Math.abs(+a.value)>10000||
         mode===2&&(+a.value<(q.lo ? .25 : .01)||+a.value>100))return fields();

      const v=values(q).slice();v[i]=+a.value;setValues(v);commit()
    };
    l.append(u,a);el('coords').append(l)
  }
  let volume=false;
  el('bounds').onclick=()=>{volume=!volume;press('bounds',volume);invalidate()};
  el('vRange').oninput=e=>{
    sliding=true;
    if(tab==='lights')scene.preview(tab,index,'gain',+e.target.value);
    else scene.preview(tab,index,'scale',[+e.target.value]);
    if(tab==='probes')fields();
    else el('vValue').textContent=(+e.target.value).toFixed(2)+' ×';
  };
  el('vRange').onchange=()=>{commit();sliding=null};
  el('lightColor').onchange=e=>{
    scene.preview(tab,index,'color',e.target.value.slice(1).match(/../g).map(a=>parseInt(a,16)/255));
    commit()
  };
  el('zone').onclick=()=>channel(pass===6?0:6);
  el('capture').onclick=()=>api.recapture(index);
  el('add').onclick=()=>{
    if(grab||sliding||tab==='assets'||state()[tab].length>=limit)return;
    choose(scene.add(tab,camera()))
  };
  el('deleteRig').onclick=()=>{
    if(!selected()||tab==='assets'||grab||sliding)return;
    scene.remove(tab,index);choose(-1)
  };
  const screen=e=>[e.clientX,e.clientY];
  let handles=[],cam;
  function draw(){
    if(!open())return;
    const q=selected();
    const view=api.camera(),key=json([view,innerWidth,innerHeight,tab,index,mode,volume,api.status().revision,grab?.i,document.body.classList.contains('vFold')]);
    if(lastWire===key)return;
    lastWire=key;cam=camera();
    const next=layout({q,tab,mode,volume,axis:grab?.i,cam,colors,dimensions:q?values(q).length:0,
      folded:el('vCard').classList.contains('collapsed'),width:innerWidth,height:innerHeight});
    handles=next.handles;wire.innerHTML=next.svg;el('focus').title=next.title
  }
  function angle(handle,p){
    const {a,b,origin}=handle,[x,y]=sub(p,origin);
    const d=Math.sign(a[0]*b[1]-a[1]*b[0]);
    return Math.atan2(d*(a[0]*y-a[1]*x),d*(x*b[1]-y*b[0]))
  }
  wire.onpointerdown=e=>{
    if(grab||sliding||cameraBusy())return;
    const axis=e.target.closest('[data-axis]');
    if(!axis||!selected())return;

    const i=+axis.dataset.axis,start=screen(e),q=selected(),handle=handles[i];
    grab={id:e.pointerId,i,handle,start,cam,values:values(q).slice(),
      depth:cam.project(q.p)?.[2]??Math.max(.25,norm(sub(q.p,cam.eye))),angle:mode===1?angle(handle,start):0,total:0};
    root.classList.toggle('manipulating',true);wire.setPointerCapture(e.pointerId);invalidate()
  };
  wire.onpointermove=e=>{
    if(grab?.id!==e.pointerId||!selected())return;
    const g=grab,{i,handle}=g,v=g.values.slice(),d=sub(screen(e),g.start);
    const step=(value,k)=>snap||e.shiftKey?Math.round(value/k)*k:value;
    if(mode===0){
      if(i===3){
        const {R,U,scale}=g.cam;
        const delta=add(mul(R,2*d[0]*g.depth/(innerWidth*scale[0])),mul(U,-2*d[1]*g.depth/(innerHeight*scale[1])));
        setValues(add(v,delta.map(x=>step(x,.05))))
      }else{
        v[i]+=step(dot(d,handle.vector)/dot(handle.vector,handle.vector),.05);setValues(v)
      }
    }else if(mode===1){
      const next=angle(handle,screen(e)),a=next-g.angle;
      g.total+=Math.atan2(Math.sin(a),Math.cos(a));g.angle=next;
      scene.preview(tab,index,'spin',mul(math.axes[i],step(g.total*180/Math.PI,15)));fields()
    }else{
      const f=Math.exp((i===3?(d[0]-d[1])*.71:dot(d,handle.dir))/116);
      if(i===3){
        const ratio=clamp(step(f,.1),(.01/Math.min(...v)),100/Math.max(...v));
        setValues(mul(v,ratio))
      }else{v[i]=step(v[i]*f,tab==='assets' ? .1 : .05);setValues(v)}
    }
  };
  function cancel(){
    if(!grab)return;
    scene.cancel();grab=null;root.classList.toggle('manipulating',false);
    refresh()
  }
  wire.onpointercancel=cancel;
  wire.onlostpointercapture=e=>{
    if(grab?.id===e.pointerId){grab=null;root.classList.toggle('manipulating',false);commit();invalidate()}
  };
  function tick(now){
    const {revision,remaining,state:phase}=api.status();
    if(!open()||pass!==6||tab!=='probes'||index<0||changing||grab||sliding||cameraBusy()||remaining||phase==='pending')return;
    const key=json([api.camera(),innerWidth,innerHeight,revision,index,api.profile()]);
    if(key!==sample){sample=key;due=now+110;return}
    if(due&&now>=due){due=0;api.measure()}
  }
  function read({field,mix,dominant,kind}){
    if(!open()||pass!==6||index<0)return;
    const valid=kind==='probe',pct=(100*mix*field).toFixed(1).replace('.',',');
    el('contribution').textContent=valid?'Mistura '+Math.round(100*mix)+'%  ×  campo '+Math.round(100*field)+'%':'';
    el('dominant').textContent=valid?'Maior · '+dominant:'';
    el('share').textContent=kind==='empty'?'Sem superfície':kind==='local'?'Panorama local':!valid?'Sem cobertura':'S'+String(index+1).padStart(2,'0')+'  ·  '+pct+' %'
  }
  const cameraList=el('vCamera');
  scene.views.forEach((v,i)=>cameraList.add(new Option(v.label,i)));
  cameraList.onchange=()=>{api.place(+cameraList.value);cameraList.blur()};
  async function toggle(){
    if(!api.ready()||changing||grab||sliding)return;
    const show=!open();api.stop();fold(false);
    await channel(0);
    root.hidden=!show;document.body.classList.toggle('scanning',show);invalidate()
  }
  el('vTune').onclick=api.openSettings;
  el('scanOpen').disabled=false;el('scanOpen').onclick=el('vExit').onclick=toggle;
  function hotkey(e){
    if(open()&&e.code==='Escape'){if(grab)cancel();else toggle();return true}
    if(open()&&e.target.matches('input,select'))return true;
    if(e.code==='KeyV'&&!e.repeat){toggle();return true}
    if(!open())return false;
    if(grab||sliding)return true;
    const key=['Digit1','Digit2','Digit3'].indexOf(e.code);
    if(key>=0){setMode(key);return true}
    if(e.ctrlKey&&e.code==='KeyZ'){e.preventDefault();run(scene.undo);return true}
    return !/^(Key[WASDQE]|Arrow(Left|Right|Up|Down)|ShiftLeft)$/.test(e.code)
  }
  el('giPre').onclick=()=>api.setGI(false);
  el('giNew').onclick=()=>api.setGI(true);
  function showGI(enabled,phase,text){
    for(const [id,on] of [['giPre',!enabled],['giNew',enabled]]){
      press(id,on);el(id).disabled=phase==='preview'
    }
    el('scanState').textContent=text;el('scanState').setAttribute('data-gi',phase);
    report()
  }
  return {draw,hotkey,outlined,read,tick,showGI,
    view:()=>({channel:pass,probe:tab==='probes'?index:-1,outline:outlined()}),
    dragging:()=>!!grab,paused:()=>!!(changing||grab||(open()&&cameraBusy())||sliding)}
}
