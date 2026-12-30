import {clamp} from '../../contracts/math.mjs';

export function showMaterials({el,scene,index,selected,slot,choose}){
  const a=scene.catalog[index],details=el('details'),slots=el('slots');
  details.replaceChildren();slots.replaceChildren();
  el('vHint').hidden=!!a;
  if(!a)return;
  if(!Object.hasOwn(a.slots,slot))slot=+Object.keys(a.slots)[0];
  for(const [k,label] of Object.entries(a.slots)){
    const button=document.createElement('button');button.textContent=label;
    button.setAttribute('aria-pressed',String(+k===slot));button.onclick=()=>{choose(+k)};slots.append(button)
  }
  const m=scene.material(index,slot);
  if(!m)return;
  const q=m;
  function row(label,value,meter=false){
    const a=document.createElement('span'),b=document.createElement('b');
    a.textContent=label;b.textContent=value;details.append(a,b);
    if(meter){const i=document.createElement('i');i.style.setProperty('--value',100*clamp(+value,0,1)+'%');details.append(i)}
  }
  row('Triângulos',(a.triangles).toLocaleString('pt-PT'));
  row('Cor base',m.texture?m.texture+'² · imagem':'Pigmento');
  if(q.color){
    const srgb=q.color.slice(0,3).map(v=>Math.round(255*clamp(v<=.0031308?12.92*v:1.055*v**(1/2.4)-.055,0,1)));
    const hex='#'+srgb.map(c=>c.toString(16).padStart(2,'0')).join('').toUpperCase();
    row('Pigmento sRGB',hex);
    details.children[details.children.length-1].style.setProperty('--pigment',hex);
    details.children[details.children.length-1].classList.toggle('pigment',true)
  }
  row('Rugosidade',(m.rough).toFixed(3),true);
  row('Metálico',q.metal!=null?q.metal.toFixed(2):m.metalMap?'Mapa':'F₀ fixo');
  if(m.F0!==undefined)row('F₀ dielétrico',(m.F0*100).toFixed(2)+' %');
  if(q.ior)row('IOR',q.ior.toFixed(3));
  if(q.anisotropy)row('Anisotropia',q.anisotropy.toFixed(2),true);
  if(q.subsurface)row('Dispersão',q.subsurface.toFixed(2),true);
  if(q.coat)row('Verniz',q.coat.toFixed(2),true);
  if(q.transmission)row('Transmissão',q.transmission.toFixed(2),true);
  if(m.recipe){row('Mapas '+m.finishSide+'²','Normal · rug. · AO');row('Superfície',({woven:'Trama',grain:'Veio',pebble:'Grão',mineral:'Mineral'})[m.recipe])}
  else if(m.metalMap)row('Mapas','Normal · rug. · metal');
  if(m.threads)row('Fios / m',Math.round(m.threads));
  if(m.emit)row('Emissão',m.emit.toFixed(2));
  const ext=a.extent;
  if(ext)row('Dimensões locais',ext.map((x,i)=>(2*x*selected.scale[i]).toFixed(2)).join(' × ')+' m');
  
}
