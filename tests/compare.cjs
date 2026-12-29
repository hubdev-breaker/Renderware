// Exercise both offline comparison controls, including the two input types.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
for(const page of ['review','surfaces']){
 const dir=path.resolve(process.argv[2]||path.join(__dirname,'..'),'docs',page);
 const html=fs.readFileSync(path.join(dir,'index.html'),'utf8');
 const lookup={},loaded=new Set;
 function element(){return {children:[],append(b){this.children.push(b)},setAttribute(){},click(){this.onclick()},
    style:{setProperty(k,v){this[k]=v}},
    set src(s){assert.ok(fs.existsSync(path.join(dir,s)),s);loaded.add(s)},
    querySelector:select,querySelectorAll:()=>[element(),element()]}}
 function select(k){if(k==='button')return select('nav').children[0];return lookup[k]??=element()}
 const document={querySelector:select,createElement:element,getElementById:k=>select('#'+k),querySelectorAll:()=>select('nav').children};
 const ctx=vm.createContext({document});
 vm.runInContext(html.split('<script>')[1].split('</script>')[0],ctx);
 const buttons=select('nav').children;
 assert.equal(buttons.length,page==='surfaces'?8:10);
 for(const b of buttons)b.click();
 const slider=select(page==='surfaces'?'input':'input[type=range]');
 slider.value=27;slider.oninput();
 assert.equal(select(page==='surfaces'?'figure':'#frame').style['--cut'],'27%');
 if(page==='review'){select('#probes').click();select('#prior').click()}
 assert.equal(loaded.size,page==='surfaces'?16:11);
 console.log('PASS',page,buttons.length,'selectors, slider and',loaded.size,'linked images');
}
