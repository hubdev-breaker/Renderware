// Exercise all 12 states and test links without an HTTP server.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const folder='docs/gi/',html=fs.readFileSync(folder+'index.html','utf8'),els={};
const make=()=>({value:'',children:[],add(c){this.children.push(c);if(!this.value)this.value=c.value},
  setProperty(){},style:{setProperty(){}},scrollIntoView(){},setAttribute(k,v){this[k]=v},
  append(c){this.children.push(c);if(c.id)els[c.id]=c},replaceChildren(){this.children=[]}});
for(const [,id] of html.matchAll(/ id="([^"]+)"/g))els[id]=make();
const app=vm.createContext({document:{createElement:make,getElementById:x=>els[x]},location:{hash:''},
  Option:class{constructor(name,value){this.value=value}}});
vm.runInContext(fs.readFileSync(folder+'data.js','utf8')+html.split('<script>')[1].split('</script>')[0],app);
assert.equal(els.a.value,'quality');
assert.equal(els.b.value,'ref');
for(const [,file] of html.matchAll(/(?:href|src)="([^"/]+\.png)"/g))assert(fs.existsSync(folder+file));
for(const name of ['Casa','Aurea']){
  const demo=fs.readFileSync('dist/'+name+'.html','utf8');
  const {catalog,lighting}=JSON.parse(demo.split('const assets=')[1].split(';\n')[0]);
  assert(html.includes('../dist/'+name+'-move.html?view='));
  els[name].onclick();
  assert(els.left.src.startsWith(name+'-'));
  for(const v of els.cases.children){
    v.onclick();
    for(const mode of ['quality','fixed','pre','legacy','new','current','ref']){
      els.a.value=mode;els.a.onchange();
      const launch=new URL(els.play.href,'https://example.org/docs/gi/index.html');
      assert.equal(launch.searchParams.get('gi'),['pre','fixed'].includes(mode)?null:'hybrid');
      assert(fs.existsSync(folder+els.left.src));assert(fs.existsSync(folder+els.right.src))
    }
    const url=new URL(els.play.href,'https://example.org/docs/gi/index.html');
    assert.equal(url.pathname,'/dist/'+name+'.html');
    assert.equal(url.searchParams.get('view'),name==='Casa'?'2':'0');
    if(v.id==='case-base')continue;
    const change=JSON.parse(url.searchParams.get('edit'));
    if(change.object)assert(catalog.some(q=>q.label===change.object.name));
    else assert(lighting.area[change.light.source]);
    assert.equal(els.scores.children.length,6);
  }
}
console.log('PASS: both cameras, all ten edits, gallery images, launch data and mode switches')
