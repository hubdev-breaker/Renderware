import {sourceFrom} from './resources/chunks.mjs';
import {createSession} from './session.mjs';
import {createWebGL2} from './renderer/webgl2/renderer.mjs';

// The public runtime has no DOM, input polling, inspector or animation loop.
// The host supplies a context, asset decoder and the view on each tick.
export async function createEngine(gl,data,resources,options={}){
  if(data?.assetVersion!==1)throw Error('Formato de recursos incompatível.');
  const {progress=()=>{},notice=()=>{},initial='medium',hybrid=!!data.variant,launch}=options;
  if(data.correction){
    progress('iluminação da variante');
    const {atlas,patch}=data.correction;
    const read=part=>sourceFrom(part,resources.readPart);
    data={...data,correction:{...data.correction,atlas:await read(atlas),patch:await read(patch)}}
  }
  const renderer=await createWebGL2(gl,data,resources,progress,notice);
  const output=await renderer.select(initial,false,false,'total');
  let changed=true,busy=false;
  const invalidate=()=>{changed=true};
  const {space,controls,lighting,transforms}=createSession(data,output,invalidate,hybrid,launch);
  async function select(mode,compact=renderer.quality().compact,
                        adaptive=renderer.quality().adaptive,component=renderer.quality().component){
    if(busy)return false;
    const previous=renderer.quality();
    busy=true;
    try{
      await renderer.select(mode,compact,adaptive,component);
      if(mode!==previous.mode)lighting.atlasChanged();
      invalidate();return true
    }finally{busy=false}
  }
  function frame(view,{dirty=false,measure=false,paused=false}={}){
    if(busy)return;
    if(!dirty&&!measure&&!changed&&!lighting.hasWork())return;
    lighting.flush();
    renderer.setHybrid(lighting.applied());
    const {component,mode}=renderer.quality();
    const redraw=dirty||changed;
    changed=false;
    let face=null;
    if(!view.study&&component==='total'&&!measure&&!paused)face=lighting.next();
    if(face){
      const deadline=performance.now()+2;
      let budget=redraw||mode==='light'?1:mode==='maximum'?2:3;
      do{
        renderer.render(view,transforms,lighting.parameters(),face);
        if(face.needsRest)lighting.rememberRest(face.tile);
        lighting.end(face);
        face=--budget>0&&!changed&&performance.now()<deadline?lighting.next():null
      }while(face)
    }
    const sample=measure?renderer.render(view,transforms,lighting.parameters(),null,true):null;
    if(!redraw&&!changed)return sample?{sample,drawn:false}:undefined;
    renderer.render(view,transforms,lighting.parameters());
    return {drawn:true,sample}
  }
  const needsFrame=()=>changed||lighting.hasWork();
  function frameWorld(view,options){return frame({...view,pose:space.localPose(view.pose)},options)}
  return Object.freeze({space,frameWorld,controls,select,needsFrame,quality:renderer.quality,frame,maxSize:renderer.maxSize,verify:renderer.verify})
}
