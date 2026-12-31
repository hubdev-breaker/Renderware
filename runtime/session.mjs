import {createFrame} from './scene/frame.mjs';
import {createScene} from './scene/state.mjs';
import {createLighting} from './lighting/state.mjs';

// No window, panel or graphics context required. The caller supplies storage.
export function createSession(data,output,invalidate,hybrid=!!data.variant,launch){
  const space=createFrame(data.frame);
  const {model,commands}=createScene(data,(phase,group)=>lighting.changed(phase,group));
  const {field,upload,finish}=output;
  const sink={upload,finish,field:{publish:field.publish,clear:field.clear}};
  const lighting=createLighting(model,data,sink,invalidate,hybrid,launch);
  const controls=Object.freeze({scene:commands,status:lighting.status,
    setHybrid:lighting.select,recapture:lighting.schedule});
  return {space,controls,lighting,transforms:model.transforms}
}
