const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync('out/Materiais.html','utf8');
const script=html.split('<script>')[1].split('</script>')[0];
const items={},noop=()=>{};
let draws=0;
const g=new Proxy({getShaderParameter:()=>true,getProgramParameter:()=>true,drawArrays:()=>draws++},{get:(o,key)=>o[key]??noop});
function element(){return {children:[],appendChild(b){this.children.push(b)},style:{},setAttribute(k,v){this[k]=v},getContext:()=>g,value:0}}
const el=id=>items[id]??=element();
vm.runInNewContext(script,{document:{getElementById:el,createElement:element},console});
assert.equal(el('tabs').children.length,4);
for(const b of el('tabs').children){
 b.onclick();assert.equal(el('title').textContent,b.textContent);assert(!el('ref').hidden);
 el('cut').value=37;el('cut').oninput();assert.equal(el('line').style.left,'37%');
 el('angle').value=60;el('angle').oninput();assert(el('ref').hidden);
 el('reset').onclick();assert(!el('ref').hidden);
 el('effect').value=0;el('effect').oninput();assert(el('ref').hidden);
 el('reset').onclick();assert(!el('ref').hidden);
}
assert.equal(draws,21);
console.log('Studio controls, comparison and reset passed in stub DOM');
