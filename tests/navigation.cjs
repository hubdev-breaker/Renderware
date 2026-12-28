const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../core/motion.js','utf8');
for(const path of process.argv.slice(2)){
  const data=JSON.parse(fs.readFileSync(path,'utf8'));
  const scope={assets:{navigation:data.navigation||{}}};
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
    for(let i=0;i<500;i++){
      scope.move(p,.11*Math.cos(i*.05),.11*Math.sin(i*.05),Math.sin(i)*.03);
      assert.ok([p.x,p.y,p.z].every(Number.isFinite))
    }
  }
  console.log(path,samples,'tour samples;',data.views.length*500,'movement steps')
}
