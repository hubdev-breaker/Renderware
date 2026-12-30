export function createMeter(el,canvas){
  const meter=el('meter');
  let lastDraw=null,since=0,frames=0;
  const frameTimes=[];
  function showRate(rate){
    const sorted=frameTimes.slice().sort((a,b)=>a-b);
    const p95=sorted.length>=10?' · p95 '+sorted[Math.ceil(.95*sorted.length)-1].toFixed(1)+' ms':'';
    meter.textContent=canvas.width+' × '+canvas.height+' · '+rate+' fps'+p95
  }
  function restartMeter(){
    frameTimes.length=0;lastDraw=null;since=frames=0;showRate("0.0")
  }
  el('fps').onclick=()=>{
    meter.hidden=!meter.hidden;restartMeter();
    el('fps').setAttribute('aria-pressed',String(!meter.hidden))
  };
  function count(now,drawn){
    if(!drawn){
      if(lastDraw!==null&&now-lastDraw>=900)restartMeter();
      return
    }
    if(!meter.hidden){
      if(lastDraw===null)since=now;
      else {
        frames++;frameTimes.push(now-lastDraw);
        if(frameTimes.length>120)frameTimes.shift()
      }
      lastDraw=now;
      if(now-since>=750&&frames){
        showRate((1000*frames/(now-since)).toFixed(1));
        since=now;frames=0
      }
    }
  }
  return {count,reset:restartMeter}
}
