// Offline entry only. Reuse the runtime's canonical transform and light math.
// No renderer, DOM, worker or animation loop is involved.
import {createScene} from '../../runtime/scene/state.mjs';
import {lightChanges,objectChanges} from '../../runtime/lighting/changes.mjs';
import {transportSolver} from '../../runtime/lighting/solver.mjs';

const chunks=[];
for await(const chunk of process.stdin)chunks.push(chunk);
const data=JSON.parse(Buffer.concat(chunks).toString('utf8'));
const {model}=createScene(data);
const {lights}=lightChanges(model),edits=objectChanges(model);
if(edits.length||lights.length){
  const {area,sun}=data.lighting;
  const field=transportSolver({...data.occluders,area,sun})({edits,lights});
  if(field.clipped)throw Error('Occlusion leaves the lighting volume. Recompile the scene.');
  const {lo=null,size=null,patch,rgb}=field;
  const bytes=Buffer.from(rgb.buffer,rgb.byteOffset,rgb.byteLength);
  if(new Uint8Array(new Uint16Array([1]).buffer)[0]!==1)bytes.swap32();
  process.stdout.write(JSON.stringify({lo,size,length:bytes.length})+'\n');
  process.stdout.write(bytes);
  if(patch)process.stdout.write(patch)
}
