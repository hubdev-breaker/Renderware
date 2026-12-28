const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../core/motion.js','utf8');
for(const path of process.argv.slice(2)){
  const data=JSON.parse(fs.readFileSync(path,'utf8'));
  const scope={Math,assets:{navigation:data.navigation||{}}};
  vm.runInNewContext(source,scope);
  const nav=data.navigation||{},route=nav.route||[];
  let samples=0;
  if(route.length){
    for(const [t,x,y,z,a,b] of route){
      let p=scope.tourAt(t);
      for(const [i,v] of [p.x,p.y,p.z,p.a,p.b].entries())assert.ok(Math.abs(v-[x,y,z,a,b][i])<1e-6)
    }
    for(let t=0;t<route.at(-1)[0];t+=.05){
      assert.ok(Object.values(scope.tourAt(t)).every(Number.isFinite));samples++
    }
  }
  for(const {pose:[x,y,z]} of data.views){
    const p={x,y,z};
    for(let i=0;i<1500;i++){
      scope.move(p,.11*Math.cos(i*.05),.11*Math.sin(i*.05),Math.sin(i)*.03);
      assert.ok([p.x,p.y,p.z].every(Number.isFinite))
      if(nav.bounds)for(const [axis,v] of [p.x,p.y,p.z].entries())assert(v>=nav.bounds[2*axis]&&v<=nav.bounds[2*axis+1])
      for(const [a,b,c,d,r] of nav.boxes||[]){
        const ux=Math.max(0,a-p.x,p.x-b),uy=Math.max(0,c-p.y,p.y-d);
        assert(Math.hypot(ux,uy)>=r-1e-7,JSON.stringify({path,x,y,i,p,a,b,c,d,r}))
      }
      for(const [a,b,c,d,h] of nav.ceilings||[])if(p.x>a&&p.x<b&&p.y>c&&p.y<d)assert(p.z<=h)
    }
  }
  console.log(path,samples,'tour samples;',data.views.length*1500,'movement steps')
}

const free={Math,assets:{}},point={x:0,y:0,z:0};vm.runInNewContext(source,free);
free.move(point,.5,-1,2);assert(Math.abs(point.z-2)<1e-8);
const thin={Math,assets:{navigation:{boxes:[[0,0,0,0,.01]]}}};
vm.runInNewContext(source,thin);const p={x:-.1,y:0,z:0};
thin.move(p,.3,0,0);assert(p.x<=-.01+1e-7);
console.log('PASS: bounds, blockers, ceilings, thin obstacle and unrestricted movement');
