import {createPrograms} from './programs.mjs';
import {uploadGeometry} from './geometry.mjs';
import {uploadTextures} from './textures.mjs';
import {createLightTextures} from './lighting.mjs';
import {selectionPass} from './outline.mjs';
import {createPlanarTarget} from './reflection.mjs';
import {bindChannel,decodeSample} from './diagnostics.mjs';

// Owns one graphics context. All profile changes, passes and reads use this instance.
export async function createWebGL2(gl,assets,resources,progress,notice){
  if(!gl)throw Error('WebGL 2 indisponível. Abre o HTML num navegador com aceleração gráfica.');
  if(gl.getParameter(gl.MAX_TEXTURE_SIZE)<4096)throw Error('A GPU tem de suportar texturas de 4096 px.');
  if(gl.getParameter(gl.MAX_3D_TEXTURE_SIZE)<Math.max(...assets.grid))
    throw Error('A GPU não suporta o volume de oclusão de '+assets.grid.join('×')+'.');
  const compile=createPrograms(gl,assets);
  const {reflectionTarget,releaseMirror}=createPlanarTarget(gl);
  const maxSize=gl.getParameter(gl.MAX_RENDERBUFFER_SIZE);
  const tex=gl.TEXTURE_2D;
  let hybrid=false,uniforms,output,quality=Object.freeze({mode:null,compact:false,adaptive:false,component:'total'});
  const programFor=(name,sparse,adapt)=>compile(name,sparse,adapt,hybrid);
  progress('geometria');
  const {pages,elements,indexType}=await uploadGeometry(gl,assets,resources);
  const loadMaps=await uploadTextures(gl,assets,resources,progress);
  const outline=selectionPass(gl,assets,pages,elements,indexType);
  const plane=assets.render.reflectionPlane;
  function activateProgram(next){
    gl.useProgram(next.prog);uniforms=next.locations;
    ['light','grain','viewLut','environmentMap','sunVisibility','distances'].forEach((key,i)=>gl.uniform1i(uniforms[key],i));
  }
  async function select(name,sparse,adapt,layer){
    const {mode,compact,adaptive,component}=quality;
    if(!Object.hasOwn(assets.profiles,name)||!['total','direct','indirect'].includes(layer))throw Error('Invalid quality settings');
    progress('shader '+name);
    const next=programFor(name,sparse,adapt);
    const changeAtlas=!mode||assets.profiles[name].atlas!==assets.profiles[mode].atlas;
    const small=assets.profiles[name].small;
    const changes=[];
    if(layer!==component||(changeAtlas&&layer==='total'))
      changes.push([0,layer==='total'?(small?assets.mapSmall:assets.map):assets[layer]]);
    if(!mode||adapt!==adaptive)changes.push([3,adapt?assets.radiance:assets.field]);
    if(changeAtlas||sparse!==compact)changes.push([4,sparse?(small?assets.compactSmall:assets.compactSun):(small?assets.sunSmall:assets.sun)]);
    if(changes.length)await loadMaps(changes);
    activateProgram(next);
    const side=assets.profiles[name].captureSize;
    if(!output)output=createLightTextures(gl,assets,side);
    else if(mode!==name){
      try{output.resize(side)}catch(error){error.fatal=true;throw error}
    }
    quality=Object.freeze({mode:name,compact:sparse,adaptive:adapt,component:layer});
    return output
  }
  function setHybrid(value){
    if(hybrid===value)return;
    hybrid=value;
    const {mode,compact,adaptive}=quality;
    activateProgram(programFor(mode,compact,adaptive))
  }
  function render({pose:p,projection,only=false,study=false,channel=0,probe=-1,outline:id=-1,cssWidth},
                  transforms,parameters,face=null,readPoint=false){
    const {mode,compact,adaptive,component}=quality;
    const {gateScale,gateShift,viewRect,tanX,tanY,width,height}=projection;
    const c=Math.cos(p.a),s=Math.sin(p.a),h=Math.cos(p.b),v=Math.sin(p.b);
    function draw(pass,stage=0){
      const flip=pass===1?-1:1,zEye=pass===1?2*plane-p.z:p.z;
      function camera(u){
        output.bind(u,stage,parameters);bindChannel(gl,u,channel,probe,face,readPoint);
        gl.uniform1i(u.finishMap,8);
        gl.uniform1i(u.transformed,0);
        gl.uniform1i(u.hasPlane,Number(plane!==undefined&&p.z>plane+.004&&mode!=='light'));
        if(face){
          for(const key of ['eye','R','U','F'])gl.uniform3fv(u[key],face[key]);
          gl.uniform2f(u.scale,1,1);gl.uniform2f(u.shift,0,0);
          gl.uniform1i(u.reflectionPass,0);gl.uniform1i(u.planarMap,2);
          return
        }
        gl.uniform2fv(u.scale,gateScale);gl.uniform2fv(u.shift,gateShift);
        gl.uniform3f(u.eye,p.x,p.y,zEye);gl.uniform3f(u.R,c,-s,0);gl.uniform3f(u.U,-s*v,-c*v,h*flip);gl.uniform3f(u.F,s*h,c*h,v*flip);
        if(plane!==undefined){
          gl.uniform1i(u.reflectionPass,pass);gl.uniform1i(u.planarMap,pass===2?7:2);gl.uniform4f(u.viewport,...viewRect)
        }
      }
      camera(uniforms);
      let switched=false,drawIndex=0,loc=uniforms,previous=false;
      gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      for(const [offset,count,bx,by,bz,radius,gate,base] of assets.draws){
        const edit=stage===3?null:transforms.get(drawIndex++);
        if(edit?.hidden)continue;
        const x=edit?edit.p[0]:bx,y=edit?edit.p[1]:by,z=edit?edit.p[2]:bz,r=edit?edit.radius:radius;
        if(!transforms.size&&!face&&pass!==1&&Array.isArray(gate)&&p.y<gate[1]&&(p.x-gate[0])*gate[2]<gate[3]*(gate[1]-p.y))continue;
        const dx=x-p.x,dy=y-p.y,dz=flip*(z-zEye),along=s*dx+c*dy;
        const depth=h*along+v*dz;
        if(!face){
          if(depth+r<.03)continue;
          if(Math.abs(c*dx-s*dy)>Math.max(0,depth)*tanX+r*Math.hypot(1,tanX))continue;
          if(Math.abs(h*dz-v*along)>Math.max(0,depth)*tanY+r*Math.hypot(1,tanY))continue;
        }else{
          const rel=[x-face.eye[0],y-face.eye[1],z-face.eye[2]];
          const dot=b=>rel.reduce((sum,n,i)=>sum+n*b[i],0);
          if(dot(face.F)+r<.03||Math.max(Math.abs(dot(face.R)),Math.abs(dot(face.U)))>dot(face.F)+r*1.415)continue
        }
        // Local draws are contiguous and last. Skip the extra program outside the frustum.
        if(gate==='local'&&!switched){
          const local=programFor('local',false,false),u=local.locations;
          gl.useProgram(local.prog);switched=true;
          loc=u;camera(u);previous=false;
          gl.uniform1i(u.localMap,6);gl.uniform1i(u.grain,1);gl.uniform1i(u.viewLut,2);
          gl.uniform1i(u.diffuseOnly,Number(only&&!study||!!face));
          gl.uniform1i(u.component,component==='direct'?1:component==='indirect'?2:0)
        }
        if(!!edit!==previous)gl.uniform1i(loc.transformed,Number(!!edit));
        previous=!!edit;
        if(edit){
          gl.uniform3f(loc.pivot,bx,by,bz);gl.uniform3fv(loc.center,edit.p);
          gl.uniformMatrix3fv(loc.model,false,edit.matrix);
          gl.uniformMatrix3fv(loc.normalMatrix,false,edit.normal)
        }
        gl.bindVertexArray(pages.get(base));gl.drawElements(gl.TRIANGLES,count,indexType,offset)
      }
      if(switched)gl.useProgram(programFor(mode,compact,adaptive).prog)
    }
    gl.uniform1i(uniforms.diffuseOnly,Number(only&&!study||!!face));
    if(face){
      output.begin();
      if(face.needsRest){draw(0,3);output.storeRest(face.tile)}
      if(face.stage>1)gl.clearColor(128/255,128/255,128/255,1);
      draw(0,face.stage);
      if(face.stage>1)gl.clearColor(0,0,0,1);
      output.copyFace(face);
      gl.viewport(...viewRect);
      return
    }
    gl.viewport(...viewRect);
    if(readPoint){
      const x=Math.floor(width*.5),y=Math.floor((height-1)*.5);
      output.begin();gl.viewport(-x,-y,width,height);
      gl.disable(gl.DITHER);gl.enable(gl.SCISSOR_TEST);gl.scissor(0,0,1,1);draw(0);
      const id=new Uint8Array(4);gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,id);
      gl.disable(gl.SCISSOR_TEST);gl.enable(gl.DITHER);gl.bindFramebuffer(gl.FRAMEBUFFER,null);
      gl.viewport(...viewRect);
      return decodeSample(id)
    }
    const reflect=channel===0&&plane!==undefined&&p.z>plane+.004&&mode!=='light'&&(!only||study);
    if(mode==='light')releaseMirror();
    if(reflect){
      let target;
      try{target=reflectionTarget(viewRect,mode)}catch(error){
        notice(error);
        draw(0);return
      }
      gl.activeTexture(gl.TEXTURE7);gl.bindTexture(tex,null);
      gl.bindFramebuffer(gl.FRAMEBUFFER,target.fb);
      gl.viewport(0,0,target.w,target.h);draw(1);
      gl.bindFramebuffer(gl.FRAMEBUFFER,null);
      gl.bindTexture(tex,target.color);gl.generateMipmap(tex);
      gl.viewport(...viewRect)
    }
    draw(reflect?2:0);
    if(id>=0)outline(id,transforms.get(id),{eye:[p.x,p.y,p.z],R:[c,-s,0],U:[-s*v,-c*v,h],F:[s*h,c*h,v],scale:gateScale,shift:gateShift},programFor(mode,compact,adaptive).prog,{width,height,cssWidth:cssWidth||width})
  }
  function verify(){
    if(gl.getError()!==gl.NO_ERROR)throw Error('Falhou a primeira imagem WebGL. Experimenta Light.')
  }
  return {select,setHybrid,render,verify,maxSize,quality:()=>quality}
}
