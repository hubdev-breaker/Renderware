function createVisor(api){
  const {gl,canvas,invalidate}=api,root=el('vision'),wire=el('wire');
  const initial=assets.lighting,json=JSON.stringify;
  const sub=(a,b)=>a.map((x,i)=>x-b[i]),add=(a,b)=>a.map((x,i)=>x+b[i]);
  const mul=(a,k)=>a.map(x=>x*k),dot=(a,b)=>a.reduce((n,x,i)=>n+x*b[i],0);
  const norm=a=>Math.hypot(...a),unit=a=>mul(a,1/Math.max(1e-12,norm(a)));
  const press=(id,state)=>el(id).setAttribute('aria-pressed',String(state));
  const limit=24,colors=['#ff957b','#97ff96','#77ccff'];
  const math=transformMath(),light=api.lighting,{init,state,transforms}=light;
  let tab='assets',index=-1,slot=-1,pass=0,changing=false;
  let mode=0,edges=true,snap=false,lastWire='',sample='',due=0;
  let grab=null,down=null,sliding=null;
  const undo=[],redo=[];
  const selected=()=>state[tab]?.[index],open=()=>!root.hidden;
  const signal=s=>el('signal').textContent=s;
  function report(){
    const {state:phase,custom,captured,detail,remaining,modified}=light.status();
    if(phase==='pending'||phase==='partial')signal(detail);
    else if(remaining)signal((pass===4||pass===5?'Recaptura ao voltar à cena':'Recaptura em curso')+'  ·  '+remaining);
    else if(modified)signal((phase==='active'?detail:phase==='preview'?'Prévia direta':'Pré-híbrida · GI fixa')+' · exporta para o bake final');
    else if(tab==='probes')signal(custom?'Campo editável  ·  '+captured+' capturas locais':'Grelha · '+api.profile()+' · editar ativa o campo por raio');
    else signal(assets.title+'   /   '+state.lights.length+' luzes   ·   '+state.probes.length+' sondas')
  }
  function bind(u,capture,measuring){
    gl.uniform1i(u.scan,capture?-1:measuring?8:pass);
    gl.uniform1i(u.focusID,tab==='probes'?index:-1)
  }
  function history(){
    el('undoRig').disabled=!undo.length;el('redoRig').disabled=!redo.length
  }
  function remember(old=json(state)){
    undo.push(old);if(undo.length>40)undo.shift();redo.length=0;history()
  }
  function restore(s){
    light.restore(JSON.parse(s));
    for(const key in choices)if(!state[key][choices[key]])choices[key]=-1;
    index=choices[tab];
    refresh()
  }
  function moveHistory(a,b){if(a.length){b.push(json(state));restore(a.pop())}}
  el('undoRig').onclick=()=>moveHistory(undo,redo);
  el('redoRig').onclick=()=>moveHistory(redo,undo);
  el('resetRig').onclick=()=>{remember();restore(json(init))};
  function exportRig(){
    const objects=Array.from(transforms.keys(),i=>({name:assets.catalog[i].label,pivot:init.assets[i].p,...state.assets[i]}));
    return {version:2,scene:assets.title,objects,lights:state.lights,probes:state.probes}
  }
  el('saveRig').onclick=()=>{
    const blob=new Blob([JSON.stringify(exportRig(),null,2)],{type:'application/json'});
    const a=document.createElement('a');a.href=URL.createObjectURL(blob);
    a.download=assets.title+'-visor.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
  };
  el('openRig').onclick=()=>el('loadRig').click();
  el('loadRig').onchange=async e=>{
    const file=e.target.files[0];e.target.value='';
    if(!file)return;
    try{
      if(file.size>131072+assets.catalog.length*640)throw Error();
      importRig(JSON.parse(await file.text()))
    }catch{signal('Ficheiro inválido ou de outra cena.')}
  };
  function importRig(r){
      if(![1,2].includes(r.version)||r.scene!==assets.title)throw Error();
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
            if(Math.abs(dot(unit(q.u),unit(q.v)))>1e-4||dot(math.cross(unit(q.v),unit(q.u)),unit(q.normal))<.9999)throw Error();
            if(!Number.isFinite(q.gain)||q.gain<0||q.gain>6||Math.min(...q.radiance)<0||Math.min(norm(q.u),norm(q.v),norm(q.normal))<.00001)throw Error()
          }else if(!Number.isFinite(q.radius)||q.radius<=0||q.radius>100||q.lo.some((x,i)=>x>=q.hi[i]))throw Error()
        }
      }
      const items=JSON.parse(json(init.assets)),used=new Set();
      if(r.version===2){
        if(!Array.isArray(r.objects)||r.objects.length>items.length)throw Error();
        for(const {name,p,pivot,rotation,scale,hidden=false} of r.objects){
          const i=assets.catalog.findIndex(a=>a.label===name);
          if(i<0||used.has(i)||![p,pivot,rotation,scale].every(vector)||norm(sub(pivot,items[i].p))>.002||
             scale.some(x=>x<.01||x>100))throw Error();
          if(typeof hidden!=='boolean')throw Error();
          used.add(i);items[i]={p,rotation,scale,...(hidden?{hidden:true}:{})}
        }
      }
      remember();restore(json({assets:items,lights:r.lights,probes:r.probes}))
  }
  // The comparison sheet links one edit and a camera, with no server or
  // cross-page storage. Validate through the same importer used for files.
  function example(search){
    if(!search)return;
    try{
      const url=new URLSearchParams(search);
      if(!url.has('view')&&!url.has('edit'))return;
      const v=Number(url.get('view'));
      if(!Number.isInteger(v)||!assets.views[v])return;
      const data=url.get('edit');
      if(data){
        if(data.length>4096)throw Error();
        const change=JSON.parse(data);
        const r=JSON.parse(json(exportRig()));
        if(change.scene!==r.scene)throw Error();
        if(change.object)r.objects=[change.object];
        else if(Number.isInteger(change.light?.source)&&r.lights[change.light.source])r.lights[change.light.source]=change.light;
        else throw Error();
        importRig(r)
      }
      api.place(v)
    }catch{signal('Exemplo de iluminação inválido.')}
  }
  const labels=['Cena','Albedo','Normais','Rugosidade','Direta','Indireta','Sondas','Só luz'];
  async function channel(i){
    if(changing||grab||!api.ready())return;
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
    index=state[tab][i]?i:-1;choices[tab]=index;slot=-1;sample='';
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
    if(q.color){
      const srgb=q.color.slice(0,3).map(v=>Math.round(255*clamp(v<=.0031308?12.92*v:1.055*v**(1/2.4)-.055,0,1)));
      const hex='#'+srgb.map(c=>c.toString(16).padStart(2,'0')).join('').toUpperCase();
      row('Pigmento sRGB',hex);
      details.children[details.children.length-1].style.setProperty('--pigment',hex);
      details.children[details.children.length-1].classList.toggle('pigment',true)
    }
    row('Rugosidade',(m.rough??q.rough??0).toFixed(3),true);
    row('Metálico',q.metal!=null?q.metal.toFixed(2):m.rmTile!=null?'Mapa':'F₀ fixo');
    if(m.F0!==undefined)row('F₀ dielétrico',(m.F0*100).toFixed(2)+' %');
    if(q.ior)row('IOR',q.ior.toFixed(3));
    if(q.anisotropy)row('Anisotropia',q.anisotropy.toFixed(2),true);
    if(q.subsurface)row('Dispersão',q.subsurface.toFixed(2),true);
    if(q.coat)row('Verniz',q.coat.toFixed(2),true);
    if(q.transmission)row('Transmissão',q.transmission.toFixed(2),true);
    if(m.recipe){row('Mapas 256²','Normal · rug. · AO');row('Superfície',({woven:'Trama',grain:'Veio',pebble:'Grão',mineral:'Mineral'})[m.recipe])}
    else if(m.rmTile!=null)row('Mapas','Normal · rug. · metal');
    if(m.surfaceDetail?.[0])row('Fios / m',Math.round(m.surfaceDetail[0]));
    if(m.emit)row('Emissão',m.emit.toFixed(2));
    const ext=a.extent;
    if(ext)row('Dimensões locais',ext.map((x,i)=>(2*x*selected().scale[i]).toFixed(2)).join(' × ')+' m');
  }
  function refresh(){
    const obj=tab==='assets',probe=tab==='probes',q=selected();
    if(probe&&pass===6){
      el('share').textContent=q?'A medir…':'Seleciona uma sonda';
      el('dominant').textContent=el('contribution').textContent='';sample=''
    }
    for(const t of ['assets','lights','probes'])press(t+'Tab',t===tab);
    const rows=obj?assets.catalog:state[tab],name=i=>obj?rows[i].label:(probe?'Sonda ':'Luz ')+String(i+1).padStart(2,'0');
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
    el('vCamera').value=el('views').value;history();report()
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
  function changed(){
    light.preview(tab==='assets'?index:undefined);
    fields()
  }
  function setValues(v){
    const q=selected();
    if(mode===0){
      const p=v.map(x=>clamp(x,-10000,10000)),d=sub(p,q.p);
      if(q.lo){q.lo=add(q.lo,d);q.hi=add(q.hi,d)}
      q.p=p
    }else if(mode===1){
      v=v.map(x=>x%360);
      if(q.u)math.orient(q,math.rotation(v));else q.rotation=v
    }else math.resize(q,v.map(x=>clamp(x,q.lo ? .25 : .01,100)));
    changed()
  }
  function commit(old){
    if(old&&old!==json(state))remember(old);
    light.commit();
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

      const prev=json(state),v=values(q).slice();v[i]=+a.value;setValues(v);commit(prev)
    };
    l.append(u,a);el('coords').append(l)
  }
  let volume=false;
  el('bounds').onclick=()=>{volume=!volume;press('bounds',volume);invalidate()};
  el('vRange').oninput=e=>{
    sliding??=json(state);
    selected()[tab==='lights'?'gain':'radius']=+e.target.value;
    if(tab==='probes')fields();
    else el('vValue').textContent=(+e.target.value).toFixed(2)+' ×';
    light.preview()
  };
  el('vRange').onchange=()=>{commit(sliding);sliding=null};
  el('lightColor').onchange=e=>{
    const old=json(state),q=selected(),peak=Math.max(.01,...q.radiance);
    q.radiance=e.target.value.slice(1).match(/../g).map(a=>peak*(parseInt(a,16)/255)**2.2);
    commit(old)
  };
  el('zone').onclick=()=>channel(pass===6?0:6);
  el('capture').onclick=()=>light.schedule(index);
  el('add').onclick=()=>{
    const rows=state[tab];if(rows.length>=limit)return;
    remember();
    const {eye,F,R,U,shift,scale}=camera(),p=add(eye,mul(add(F,add(mul(R,-shift[0]/scale[0]),mul(U,-shift[1]/scale[1]))),1.35));
    if(tab==='lights'){
      rows.push({p,u:mul(R,.26),v:mul(U,.26),normal:F,radiance:[14,11,8],gain:1,source:-1});
    }else{
      rows.push({p,lo:add(p,[-2,-2,-1.5]),hi:add(p,[2,2,1.5]),radius:3.4,source:-1});
    }
    light.commit();choose(rows.length-1)
  };
  el('deleteRig').onclick=()=>{
    if(!selected()||tab==='assets'||grab)return;
    remember();state[tab].splice(index,1);
    light.commit();choose(-1)
  };
  const screen=e=>[e.clientX,e.clientY],middle=()=>[innerWidth*.5,innerHeight*.5];
  let handles=[],origin=[0,0],cam;
  function draw(){
    if(!open())return;
    const q=selected(),probe=tab==='probes',obj=tab==='assets',ink=probe?'#82ffdf':obj?'#d6fff1':'#ffda8e';
    const view=api.camera(),key=json([view,innerWidth,innerHeight,tab,index,mode,volume,light.status().revision,grab?.i,document.body.classList.contains('vFold')]);
    if(lastWire===key)return;
    lastWire=key;cam=camera();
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
      el('focus').title=projected?'Apontar a câmara':'Centro fora da vista · centrar';
      const landscape=innerHeight<=550&&innerWidth>520,narrow=!landscape&&innerWidth<=760,folded=el('vCard').classList.contains('collapsed');
      const span=Math.min(84,Math.max(49,innerHeight*.115),innerWidth*.20);
      const margin=span+20;
      const right=innerWidth-(narrow?6:landscape?(folded?6:277):Math.min(342,innerWidth*.42));
      const bottom=innerHeight-(narrow?(folded?75:innerHeight*.425):12);
      const top=innerWidth<=1120?117:73;
      // Proxy a pivot covered by the tools, with a leader to the true location.
      const fit=(v,a,b)=>a<b?clamp(v,a,b):(a+b)*.5;
      origin=[fit(p[0],margin,right-margin),fit(p[1],top+margin,bottom-margin)];
      const [x,y]=origin;
      if(!projected)svg+='<text x="'+x+'" y="'+(y+span+14)+'" text-anchor="middle" fill="'+ink+'" stroke="#001511" stroke-width="3" paint-order="stroke" font-size="11">Centro fora da vista</text>';
      if(norm(sub(origin,p.slice(0,2)))>2)line(origin,p,ink,'stroke-dasharray="2 5"');
      const local=mode===2&&!probe?math.basis(q):math.axes;
      const n=mode===2?values(q).length:3;
      handles=[];let tips='',previous=[];
      for(let i=0;i<n;i++){
        const c=grab?.i===i?'#fff':colors[i],axis=local[i];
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
          const vector=math.direction(cam,projected?q.p:add(cam.eye,mul(cam.F,p[2])),axis);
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
    wire.innerHTML=svg
  }
  function angle(handle,p){
    const {a,b,origin}=handle,[x,y]=sub(p,origin);
    const d=Math.sign(a[0]*b[1]-a[1]*b[0]);
    return Math.atan2(d*(a[0]*y-a[1]*x),d*(x*b[1]-y*b[0]))
  }
  wire.onpointerdown=e=>{
    if(grab||sliding||down)return;
    const axis=e.target.closest('[data-axis]');
    if(!axis||!selected())return;

    const i=+axis.dataset.axis,start=screen(e),q=selected(),handle=handles[i];
    grab={id:e.pointerId,i,handle,start,cam,values:values(q).slice(),basis:!q.lo&&math.basis(q),
      old:json(state),depth:cam.project(q.p)?.[2]??Math.max(.25,norm(sub(q.p,cam.eye))),angle:mode===1?angle(handle,start):0,total:0};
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
      const spin=math.rotation(mul(math.axes[i],step(g.total*180/Math.PI,15)));
      math.orient(selected(),g.basis.map(axis=>math.apply(spin,axis)));changed()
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
    light.restore(JSON.parse(grab.old));grab=null;root.classList.toggle('manipulating',false);
    refresh()
  }
  wire.onpointercancel=cancel;
  wire.onlostpointercapture=e=>{
    if(grab?.id===e.pointerId){const old=grab.old;grab=null;root.classList.toggle('manipulating',false);commit(old);invalidate()}
  };
  canvas.addEventListener('pointerdown',e=>{if(open())down=e.pointerId});
  canvas.addEventListener('lostpointercapture',()=>down=null);
  function tick(now){
    const {revision,remaining,state:phase}=light.status();
    if(!open()||pass!==6||tab!=='probes'||index<0||changing||grab||sliding||down!==null||remaining||phase==='pending')return;
    const key=json([api.camera(),innerWidth,innerHeight,revision,index,api.profile()]);
    if(key!==sample){sample=key;due=now+110;return}
    if(due&&now>=due){due=0;api.measure()}
  }
  function read(id){
    if(!open()||pass!==6||index<0)return;
    const field=Math.max(0,id[3]-1)/254,mix=(id[0]+256*id[1])/65535;
    const pct=(100*mix*field).toFixed(1).replace('.',',');
    const valid=id[3]&&id[2]&&id[2]!==255;
    el('contribution').textContent=valid?'Mistura '+Math.round(100*mix)+'%  ×  campo '+Math.round(100*field)+'%':'';
    el('dominant').textContent=valid?'Maior · '+id[2]:'';
    el('share').textContent=!id[3]?'Sem superfície':id[2]===255?'Panorama local':!valid?'Sem cobertura':'S'+String(index+1).padStart(2,'0')+'  ·  '+pct+' %'
  }
  const cameraList=el('vCamera');
  assets.views.forEach((v,i)=>cameraList.add(new Option(v.label,i)));
  cameraList.onchange=()=>{api.place(+cameraList.value);cameraList.blur()};
  async function toggle(){
    if(!api.ready()||changing||grab)return;
    const show=!open();api.stop();fold(false);
    await channel(0);
    root.hidden=!show;document.body.classList.toggle('scanning',show);invalidate()
  }
  el('scanOpen').disabled=false;el('scanOpen').onclick=el('vExit').onclick=toggle;
  function hotkey(e){
    if(open()&&e.code==='Escape'){if(grab)cancel();else toggle();return true}
    if(open()&&e.target.matches('input,select'))return true;
    if(e.code==='KeyV'&&!e.repeat){toggle();return true}
    if(!open())return false;
    if(grab||sliding)return true;
    const key=['Digit1','Digit2','Digit3'].indexOf(e.code);
    if(key>=0){setMode(key);return true}
    if(e.ctrlKey&&e.code==='KeyZ'){e.preventDefault();moveHistory(undo,redo);return true}
    return !/^(Key[WASDQE]|Arrow(Left|Right|Up|Down)|ShiftLeft)$/.test(e.code)
  }
  return {example,draw,bind,hotkey,outlined,read,tick,report,exportRig,
    dragging:()=>!!grab,paused:()=>changing||grab||down!==null||sliding,beauty:()=>pass===0}
}
