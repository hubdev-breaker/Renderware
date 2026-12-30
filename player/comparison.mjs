import {binary} from '../runtime/resources/binary.mjs';

export function setupComparison({el,views,refs,studio,source,notice,nav,blocked,layer,study,invalidate}){
  el('studio').hidden=!studio;
  const scenes=Object.keys(refs);
  const slider=el('slider');
  slider.oninput=()=>el('plate').style.setProperty('--cut',slider.value+'%');
  let comparison=0;
  async function compare(key){
    const ticket=++comparison;
    let reference;
    try{reference=await source(refs[key])}catch(e){if(ticket===comparison)notice(e);return}
    if(ticket!==comparison||blocked()||!await layer('total')||ticket!==comparison)return;
    nav.stop();study(true);
    document.body.classList.toggle('studying',true);el('study').hidden=false;
    for(const k of scenes)el('ref'+k).classList.toggle('active',k===key);
    el('reference').src=reference;
    el('reference').alt='Cycles · '+views[key].label;
    nav.place(key)
  }
  for(const k of scenes){
    const btn=document.createElement('button');
    btn.id='ref'+k;btn.textContent=views[k].label;
    btn.onclick=()=>compare(k);el('exit').before(btn)
  }
  el('compare').hidden=!scenes.length;
  el('compare').onclick=()=>{
    const p=nav.pose();
    const distance=k=>{const [x,y,z]=views[k].pose;return Math.hypot(x-p.x,y-p.y,z-p.z)};
    const current=el('views').value;
    compare(scenes.includes(current)?current:scenes.reduce((a,b)=>distance(a)<distance(b)?a:b))
  };
  el('exit').onclick=()=>{
    comparison++;el('reference').removeAttribute('src');
    study(false);el('study').hidden=true;document.body.classList.toggle('studying',false);nav.projection()
  };
  el('studio').onclick=async()=>{
    nav.stop();
    const frame=el('lab');
    try{if(!frame.srcdoc)frame.srcdoc=new TextDecoder().decode(binary(await source(studio)))}catch(e){notice(e);return}
    el('dialog').showModal()
  };
  el('closeLab').onclick=()=>el('dialog').close();
  el('dialog').onclose=()=>{el('lab').removeAttribute('srcdoc');invalidate()};
}
