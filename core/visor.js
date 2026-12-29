function createVisor(api){
  const {gl,canvas,invalidate}=api,root=el('vision'),wire=el('wire');
  const initial=assets.lighting,json=JSON.stringify;
  const sub=(a,b)=>a.map((x,i)=>x-b[i]),add=(a,b)=>a.map((x,i)=>x+b[i]);
  const mul=(a,k)=>a.map(x=>x*k),dot=(a,b)=>a.reduce((n,x,i)=>n+x*b[i],0);
  const norm=a=>Math.hypot(...a),unit=a=>mul(a,1/Math.max(.0001,norm(a)));
  const press=(id,state)=>el(id).setAttribute('aria-pressed',String(state));
  const limit=24,side=64,colors=['#ff957b','#97ff96','#77ccff'];
  const faces=[
    [[1,0,0],[0,-1,0],[0,0,1]],[[-1,0,0],[0,1,0],[0,0,1]],
    [[0,1,0],[1,0,0],[0,0,1]],[[0,-1,0],[-1,0,0],[0,0,1]],
    [[0,0,1],[1,0,0],[0,-1,0]],[[0,0,-1],[1,0,0],[0,1,0]]
  ];
  const init={
    lights:initial.area.map((q,i)=>({...q,source:i,gain:1})),
    probes:initial.probes.slice(0,initial.customCount??initial.probes.length).map((q,i)=>({...q,source:i,radius:q.radius??Math.max(1,norm(sub(q.hi,q.lo))*.68)}))
  };
  let state=JSON.parse(json(init)),tab='assets',index=-1,slot=-1,pass=0,changing=false;
  if(initial.area.length>limit)throw Error('O visor aceita até 24 luzes de área.');
  let edits=0,custom=false,grab=null,down=null,active=null,sliding=null;
  const undo=[],redo=[],queue=new Set(),captured=new Set();
  const selected=()=>state[tab]?.[index],open=()=>!root.hidden;
  const signal=s=>el('signal').textContent=s;
  const setUnit=i=>gl.activeTexture(gl.TEXTURE0+i);
  const array=gl.TEXTURE_2D_ARRAY,tex=gl.TEXTURE_2D;
  function texture(i,target){
    setUnit(i);gl.bindTexture(target,gl.createTexture())
  }
  texture(8,array);gl.texStorage3D(array,9,gl.RGBA8,256,256,4);
  gl.texSubImage3D(array,0,0,0,0,256,256,4,gl.RGBA,gl.UNSIGNED_BYTE,binary(assets.surfaceData));
  gl.generateMipmap(array);delete assets.surfaceData;
  texture(9,tex);
  const data=new Float32Array(72*12);
  gl.texStorage2D(tex,1,gl.RGBA32F,3,72);
  for(const key of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(tex,key,gl.NEAREST);
  texture(10,array);gl.texStorage3D(array,7,gl.RGBA8,side,side,limit*6);
  gl.texParameteri(array,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(array,k,gl.CLAMP_TO_EDGE);
  const fb=gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER,fb);
  for(const [key,format] of [[gl.COLOR_ATTACHMENT0,gl.RGBA8],[gl.DEPTH_ATTACHMENT,gl.DEPTH_COMPONENT24]]){
    const r=gl.createRenderbuffer();gl.bindRenderbuffer(gl.RENDERBUFFER,r);
    gl.renderbufferStorage(gl.RENDERBUFFER,format,side,side);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER,key,gl.RENDERBUFFER,r)
  }
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE||gl.getError()!==gl.NO_ERROR)throw Error('Erro na inicialização do visor.');
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);
  function upload(){
    edits=0;data.fill(0);
    const put=(q,sign)=>{
      const area=4*norm(q.u)*norm(q.v);
      data.set([...q.p,area,...q.normal,0,...mul(q.radiance,q.gain*sign),14],12*(24+edits++))
    };
    for(const q of init.lights){
      const current=state.lights.find(x=>x.source===q.source);
      if(json(current)!==json(q)){put(q,-1);if(current)put(current,1)}
    }
    for(const q of state.lights)if(q.source<0)put(q,1);
    state.probes.forEach((q,i)=>data.set([...q.p,q.radius,...q.lo,Math.max(0,q.source),...q.hi,captured.has(i)?i:-1],12*i));
    custom=initial.customCount!=null||captured.size>0||json(state.probes)!==json(init.probes);
    setUnit(9);gl.texSubImage2D(tex,0,0,0,3,72,gl.RGBA,gl.FLOAT,data);invalidate()
  }
  function bind(u,capture,pick){
    gl.uniform1i(u.scan,capture?-1:pick?7:pass);
    gl.uniform1i(u.captureMode,Number(!!capture));gl.uniform1f(u.curve,initial.curve||1);
    gl.uniform1i(u.rig,9);gl.uniform1i(u.captures,10);gl.uniform1i(u.finishMap,8);
    gl.uniform1i(u.focusID,tab==='probes'?index:-1);
    gl.uniform1i(u.liveCount,state.probes.length);gl.uniform1i(u.editCount,edits);
    gl.uniform1i(u.customField,Number(custom||pass===6))
  }
  function report(){
    if(active||queue.size)signal((pass===4||pass===5?'Recaptura ao voltar à cena':'Recaptura em curso')+'  ·  '+(queue.size+Number(!!active)));
    else if(edits)signal('Prévia direta  ·  GI original  ·  Exporta para o bake final');
    else if(tab==='probes')signal('Campo editável  ·  '+captured.size+' capturas locais');
    else signal(assets.title+'   /   '+state.lights.length+' luzes   ·   '+state.probes.length+' sondas')
  }
  function schedule(i){
    if(!state.probes[i])return;
    if(active?.i===i)active=null;
    queue.add(i);report();invalidate()
  }
  function affected(points){
    state.probes.forEach((q,i)=>{if(points.some(p=>norm(sub(q.p,p))<=q.radius+2))schedule(i)})
  }
  function clearCaptures(){
    captured.clear();queue.clear();active=null;
    state.probes.forEach((q,i)=>{
      if(q.source<0||norm(sub(q.p,init.probes[q.source].p))>.00001)schedule(i)
    });
    if(edits)affected(state.lights.concat(init.lights).map(q=>q.p))
  }
  function next(){
    if(changing||grab||down||sliding)return null;
    if(!active){
      const i=queue.values().next().value;
      if(i===undefined)return null;
      queue.delete(i);active={i,f:0}
    }
    const {i,f}=active,[F,R,U]=faces[f];
    return {i,f,F,R,U,eye:state.probes[i].p}
  }
  function begin(){gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.viewport(0,0,side,side)}
  function end({i,f}){
    setUnit(10);gl.copyTexSubImage3D(array,0,0,0,i*6+f,0,0,side,side);
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    if(++active.f===6){
      gl.generateMipmap(array);captured.add(i);active=null;
      upload();report()
    }
  }
  function history(){
    el('undoRig').disabled=!undo.length;el('redoRig').disabled=!redo.length
  }
  function remember(old=json(state)){
    undo.push(old);if(undo.length>40)undo.shift();redo.length=0;history()
  }
  function restore(s){
    state=JSON.parse(s);upload();clearCaptures();upload();
    if(tab!=="assets")index=Math.min(Math.max(0,index),state[tab].length-1);
    refresh()
  }
  function moveHistory(a,b){if(a.length){b.push(json(state));restore(a.pop())}}
  el('undoRig').onclick=()=>moveHistory(undo,redo);
  el('redoRig').onclick=()=>moveHistory(redo,undo);
  el('resetRig').onclick=()=>{remember();restore(json(init))};
  el('saveRig').onclick=()=>{
    const blob=new Blob([JSON.stringify({version:1,scene:assets.title,...state},null,2)],{type:'application/json'});
    const a=document.createElement('a');a.href=URL.createObjectURL(blob);
    a.download=assets.title+'-luz.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
  };
  el('openRig').onclick=()=>el('loadRig').click();
  el('loadRig').onchange=async e=>{
    const file=e.target.files[0];e.target.value='';
    if(!file)return;
    try{
      if(file.size>131072)throw Error();
      const r=JSON.parse(await file.text());
      if(r.version!==1||r.scene!==assets.title)throw Error();
      const vector=a=>Array.isArray(a)&&a.length===3&&a.every(x=>Number.isFinite(x)&&Math.abs(x)<1e5);
      for(const [key,fields] of [['lights',['p','u','v','normal','radiance']],['probes',['p','lo','hi']]]){
        if(!Array.isArray(r[key])||r[key].length>limit)throw Error();
        const seen=new Set();
        for(const q of r[key]){
          if(!Number.isInteger(q.source)||q.source< -1||q.source>=init[key].length)throw Error();
          if(q.source>=0&&seen.has(q.source))throw Error();
          seen.add(q.source);
          if(!fields.every(k=>vector(q[k])))throw Error();
          if(key==='lights'){
            if(!Number.isFinite(q.gain)||q.gain<0||q.gain>6||Math.min(...q.radiance)<0||Math.min(norm(q.u),norm(q.v),norm(q.normal))<.00001)throw Error()
          }else if(!Number.isFinite(q.radius)||q.radius<=0||q.radius>100||q.lo.some((x,i)=>x>=q.hi[i]))throw Error()
        }
      }
      remember();restore(json({lights:r.lights,probes:r.probes}))
    }catch{signal('Ficheiro inválido ou de outra cena.')}
  };
  const labels=['Cena','Albedo','Normais','Rugosidade','Direta','Indireta','Sondas'];
  async function channel(i){
    if(changing||!api.ready())return;
    changing=true;
    try{
      if(!await api.layer(i===4?'direct':i===5?'indirect':'total'))return;
      pass=i;
      if(i===6&&tab!=='probes'){tab='probes';index=nearest()}
      for(let j=0;j<labels.length;j++)press('ch'+j,j===i);
      press('zone',pass===6);refresh();invalidate()
    }finally{changing=false}
  }
  labels.forEach((name,i)=>{
    const b=document.createElement('button');b.id='ch'+i;b.textContent=name;
    b.onclick=()=>channel(i);el('channels').append(b)
  });
  function camera(){
    const {p,scale,shift}=api.camera(),s=Math.sin(p.a),c=Math.cos(p.a),v=Math.sin(p.b),h=Math.cos(p.b);
    const eye=[p.x,p.y,p.z],F=[s*h,c*h,v],R=[c,-s,0],U=[-s*v,-c*v,h];
    function project(pos){
      const d=sub(pos,eye),z=dot(d,F);
      if(z<.04)return null;
      return [(1+shift[0]+scale[0]*dot(d,R)/z)*innerWidth*.5,(1-shift[1]-scale[1]*dot(d,U)/z)*innerHeight*.5,z]
    }
    return {eye,F,R,U,project,scale}
  }
  function nearest(){
    const {eye,project}=camera();
    let id=-1,best=Infinity;
    state[tab].forEach((q,i)=>{
      const screen=project(q.p);
      const cost=(screen?Math.hypot(screen[0]-innerWidth*.4,screen[1]-innerHeight*.4):30000)+norm(sub(q.p,eye))*20;
      if(cost<best){id=i;best=cost}
    });return id
  }
  const list=el('vList');
  function fold(flag){document.body.classList.toggle('vFold',flag);el('vCard').classList.toggle('collapsed',flag);el('fold').textContent=flag?'⌃':'⌄'}
  el('fold').onclick=()=>fold(!el('vCard').classList.contains('collapsed'));
  function choose(i,k=-1){
    index=i;slot=k;fold(false);refresh();invalidate()
  }
  function activate(key){
    tab=key;
    if(pass===6&&key!=='probes')channel(0);
    choose(key==='assets'?-1:nearest())
  }
  for(const t of ['assets','lights','probes'])el(t+'Tab').onclick=()=>activate(t);
  list.onchange=()=>{choose(+list.value);list.blur()};
  el('focus').onclick=()=>{if(index>=0)api.aim(selected()?.p||assets.draws[index].slice(2,5))};
  function material(){
    const a=assets.catalog[index],details=el('details'),slots=el('slots');
    details.replaceChildren();slots.replaceChildren();
    el('vHint').hidden=!!a;
    if(!a)return;
    if(!Object.hasOwn(a.slots,slot))slot=+Object.keys(a.slots)[0];
    for(const [k,label] of Object.entries(a.slots)){
      const button=document.createElement('button');button.textContent=label;
      button.setAttribute('aria-pressed',String(+k===slot));button.onclick=()=>{slot=+k;material()};slots.append(button)
    }
    const m=(assets.draws[index][6]==='local'?assets.aux:initial.materials)[slot];
    if(!m)return;
    const q=m.principled||{};
    function row(label,value,meter=false){
      const a=document.createElement('span'),b=document.createElement('b');
      a.textContent=label;b.textContent=value;details.append(a,b);
      if(meter){const i=document.createElement('i');i.style.setProperty('--value',100*clamp(+value,0,1)+'%');details.append(i)}
    }
    row('Triângulos',(assets.draws[index][1]/3).toLocaleString('pt-PT'));
    row('Cor base',m.gamma===0&&m.gain===0?'Pigmento':m.tile>=0?assets.side+'² · imagem':'Pigmento');
    row('Rugosidade',(m.rough??q.rough??0).toFixed(3),true);
    row('Metálico',q.metal!=null?q.metal.toFixed(2):m.rmTile!=null?'Mapa':'F₀ fixo');
    if(m.F0!==undefined)row('F₀',(m.F0*100).toFixed(2)+' %');
    if(q.coat)row('Verniz',q.coat.toFixed(2),true);
    if(q.transmission)row('Transmissão',q.transmission.toFixed(2),true);
    if(m.recipe){row('Mapas 256²','Normal · rug. · AO');row('Superfície',({woven:'Trama',grain:'Veio',pebble:'Grão',mineral:'Mineral'})[m.recipe])}
    else if(m.rmTile!=null)row('Mapas','Normal · rug. · metal');
    if(m.surfaceDetail?.[0])row('Fios / m',Math.round(m.surfaceDetail[0]));
    if(m.emit)row('Emissão',m.emit.toFixed(2))
  }
  function refresh(){
    const obj=tab==='assets',probe=tab==='probes',q=selected();
    for(const t of ['assets','lights','probes'])press(t+'Tab',t===tab);
    const rows=obj?assets.catalog:state[tab],name=i=>obj?rows[i].label:(probe?'Sonda ':'Luz ')+String(i+1).padStart(2,'0');
    el('vLabel').textContent=(obj?'OBJETOS':probe?'CAPTURAS':'EMISSORES')+'   /   '+rows.length;
    el('vTitle').textContent=index>=0?name(index):obj?'Analisar superfície':'Sem seleção';
    el('materialPanel').hidden=!obj;el('rigPanel').hidden=obj;
    el('editFields').hidden=!q;el('focus').disabled=index<0;el('deleteRig').disabled=!q;
    list.replaceChildren();if(index<0)list.add(new Option('Selecionar…','-1'));
    rows.forEach((r,i)=>list.add(new Option(name(i),i)));list.value=index;
    el('add').textContent=probe?'+ Sonda':'+ Luz';el('add').disabled=rows.length>=limit;
    el('zone').hidden=el('capture').hidden=!probe;el('lightColor').hidden=probe;
    if(obj)material();
    if(q){
      el('vParam').textContent=probe?'Raio de influência':'Potência relativa';
      el('vRange').min=probe ? .25 : 0;el('vRange').max=probe?25:6;
      el('vRange').value=probe?q.radius:q.gain;
      el('vValue').textContent=(probe?q.radius:q.gain).toFixed(2)+(probe?' m':' ×');
      if(!probe){
        const peak=Math.max(...q.radiance,.001);
        el('lightColor').value='#'+q.radiance.map(x=>Math.round(255*(x/peak)**(1/2.2)).toString(16).padStart(2,'0')).join('')
      }
      fields()
    }
    el('vCamera').value=el('views').value;history();report()
  }
  function fields(){selected()?.p.forEach((v,i)=>el('axis'+i).value=v.toFixed(3))}
  function move(p){
    const q=selected(),d=sub(p,q.p);
    if(q.lo){q.lo=add(q.lo,d);q.hi=add(q.hi,d)}
    q.p=p;fields();upload()
  }
  function commit(old){
    if(!old||old===json(state))return;
    remember(old);
    const prev=JSON.parse(old)[tab][index];
    if(tab==='lights')affected([prev.p,selected().p]);
    else if(json(prev.p)!==json(selected().p))schedule(index);
    report()
  }
  for(let i=0;i<3;i++){
    const l=document.createElement('label'),a=document.createElement('input');
    l.textContent='XYZ'[i]+' · m';l.style.color=colors[i];
    a.id='axis'+i;a.type='number';a.step='.05';a.min=-10000;a.max=10000;
    a.onchange=()=>{
      if(!a.value||!Number.isFinite(+a.value)||Math.abs(+a.value)>10000)return fields();
      const prev=json(state),p=selected().p.slice();p[i]=+a.value;move(p);commit(prev)
    };
    l.append(a);el('coords').append(l)
  }
  el('vRange').oninput=e=>{
    sliding??=json(state);
    selected()[tab==='lights'?'gain':'radius']=+e.target.value;
    el('vValue').textContent=(+e.target.value).toFixed(2)+(tab==='lights'?' ×':' m');upload()
  };
  el('vRange').onchange=()=>{commit(sliding);sliding=null};
  el('lightColor').onchange=e=>{
    const old=json(state),q=selected(),peak=Math.max(.01,...q.radiance);
    q.radiance=e.target.value.slice(1).match(/../g).map(a=>peak*(parseInt(a,16)/255)**2.2);
    upload();commit(old)
  };
  el('zone').onclick=()=>channel(pass===6?0:6);
  el('capture').onclick=()=>schedule(index);
  el('add').onclick=()=>{
    const rows=state[tab];if(rows.length>=limit)return;
    remember();
    const {eye,F,R,U}=camera(),p=add(eye,mul(F,1.35));
    if(tab==='lights'){
      rows.push({p,u:mul(R,.26),v:mul(U,.26),normal:F,radiance:[14,11,8],gain:1,source:-1});
      affected([p])
    }else{
      rows.push({p,lo:add(p,[-2,-2,-1.5]),hi:add(p,[2,2,1.5]),radius:3.4,source:-1});
      schedule(rows.length-1)
    }
    choose(rows.length-1);upload()
  };
  el('deleteRig').onclick=()=>{
    if(!selected())return;
    remember();const [q]=state[tab].splice(index,1);
    if(tab==='probes')clearCaptures();else affected([q.p]);
    choose(Math.min(index,state[tab].length-1));upload()
  };
  const screen=e=>[e.clientX,e.clientY];
  let axes=[];
  function draw(){
    if(!open())return;
    if(tab==='assets'){wire.replaceChildren();return}
    const {project,eye,R,U,scale}=camera();
    let svg='';
    const q=selected(),probe=tab==='probes',ink=probe?'#90ffda':'#ffda8e';
    const line=(p,b,color,attr='')=>{
      if(!p||!b)return;
      svg+='<line x1="'+p[0]+'" y1="'+p[1]+'" x2="'+b[0]+'" y2="'+b[1]+'" stroke="'+color+'" '+attr+'/>'
    };
    if(q&&probe){
      // Draw the world-space influence boundary, clipped at the eye.
      for(let j=0;j<3;j++){
        let previous=null;
        for(let k=0;k<=64;k++){
          const v=q.p.slice(),a=k*Math.PI/32;
          v[j]+=q.radius*Math.cos(a);v[(j+1)%3]+=q.radius*Math.sin(a);
          const p=project(v);line(previous,p,'#83ffdc94');previous=p
        }
      }
      const corners=Array.from({length:8},(_,k)=>project(q.p.map((x,j)=>(k&(1<<j)?q.hi:q.lo)[j])));
      corners.forEach((x,i)=>{for(let j=1;j<=4;j*=2)if(!(i&j))line(x,corners[i+j],'#d3fff489','stroke-dasharray="4 5"')})
    }
    if(q&&!probe){
      const points=[[-1,-1],[-1,1],[1,1],[1,-1]].map(([a,b])=>project(add(add(q.p,mul(q.u,a)),mul(q.v,b))));
      points.forEach((p,i)=>line(p,points[(i+1)%4],ink));
      line(project(q.p),project(add(q.p,mul(q.normal,.55))),ink,'stroke-width="2" stroke-dasharray="4 4"')
    }
    state[tab].map((r,i)=>[project(r.p),i]).filter(([p])=>p).sort((a,b)=>b[0][2]-a[0][2]).forEach(([[x,y],i])=>{
      if(x<0||x>innerWidth||y<0||y>innerHeight)return;
      svg+='<g transform="translate('+x+' '+y+')" data-id="'+i+'"><circle r="19" fill="transparent"/><circle r="13" fill="#041415d9" stroke="'+ink+'"/><text text-anchor="middle" y="4" font-size="11" fill="'+ink+'">'+(i+1)+'</text></g>'
    });
    const origin=q&&project(q.p);
    if(origin){
      const [x,y,z]=origin;
      svg+='<circle cx="'+x+'" cy="'+y+'" r="20" fill="none" stroke="'+ink+'" stroke-width="2" stroke-dasharray="25 6"/>';
      axes=colors.map((c,i)=>{
        const axis=[R[i],-U[i]],v=norm(axis)>.08?unit(axis):[.72,.72];
        const b=[x+v[0]*81,y+v[1]*81];
        line(origin,b,'#0c16169c','stroke-width="5"');line(origin,b,c,'stroke-width="2.5"');
        svg+='<g data-axis="'+i+'" transform="translate('+b[0]+' '+b[1]+')"><circle r="20" fill="transparent"/><circle r="13" fill="'+c+'"/><text y="4" font-size="12" font-weight="bold" text-anchor="middle">'+('XYZ'[i])+'</text></g>';
        return mul(v,z*2/(innerWidth*scale[0]*Math.max(.35,norm(axis))))
      })
    }
    wire.innerHTML=svg
  }
  wire.onpointerdown=e=>{
    const id=e.target.closest('[data-id]'),axis=e.target.closest('[data-axis]');
    if(id)return choose(+id.dataset.id);
    if(!axis||grab)return;
    const i=+axis.dataset.axis;
    grab={id:e.pointerId,i,vector:axes[i],start:screen(e),p:selected().p,old:json(state)};
    wire.setPointerCapture(e.pointerId)
  };
  wire.onpointermove=e=>{
    if(grab?.id!==e.pointerId||!selected())return;
    const p=grab.p.slice();p[grab.i]+=dot(sub(screen(e),grab.start),grab.vector);
    move(p)
  };
  wire.onlostpointercapture=e=>{
    if(grab?.id===e.pointerId){commit(grab.old);grab=null}
  };
  canvas.addEventListener('pointerdown',e=>{
    if(open()&&!down)down={id:e.pointerId,p:screen(e)}
  });
  canvas.addEventListener('pointerup',e=>{
    if(down?.id!==e.pointerId)return;
    if(open()&&norm(sub(screen(e),down.p))<5&&tab==='assets')api.pick(...screen(e));
    down=null
  });
  canvas.addEventListener('lostpointercapture',()=>down=null);
  function hit(i,k){
    if(!assets.catalog[i]||!open())return;
    tab='assets';choose(i,k);
    const mark=el('cross');mark.animate([{transform:'translate(-50%,-50%) scale(2)'},{transform:'translate(-50%,-50%)'}],250)
  }
  const cameraList=el('vCamera');
  assets.views.forEach((v,i)=>cameraList.add(new Option(v.label,i)));
  cameraList.onchange=()=>{api.place(+cameraList.value);cameraList.blur()};
  async function toggle(){
    if(!api.ready()||changing)return;
    const show=!open();api.stop();fold(false);
    await channel(0);
    root.hidden=!show;document.body.classList.toggle('scanning',show);invalidate()
  }
  el('scanOpen').disabled=false;el('scanOpen').onclick=el('vExit').onclick=toggle;
  function hotkey(e){
    if(open()&&e.code==='Escape'){toggle();return true}
    if(open()&&e.target.matches('input,select'))return true;
    if(e.code==='KeyV'&&!e.repeat){toggle();return true}
    if(!open())return false;
    if(grab||sliding)return true;
    if(e.ctrlKey&&e.code==='KeyZ'){e.preventDefault();moveHistory(undo,redo);return true}
    return !/^(Key[WASDQE]|Arrow(Left|Right|Up|Down)|ShiftLeft)$/.test(e.code)
  }
  upload();return {next,begin,end,draw,bind,hotkey,hit,beauty:()=>pass===0}
}
