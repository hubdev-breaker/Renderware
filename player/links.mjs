// URL changes use the same validation and history as imported edits.
export function openExample(search,scene,place,notice){
    if(!search)return;
    try{
      const url=new URLSearchParams(search);
      if(!url.has('view')&&!url.has('edit'))return;
      const v=Number(url.get('view'));
      if(!Number.isInteger(v)||!scene.views[v])return;
      const data=url.get('edit');
      if(data){
        if(data.length>4096)throw Error();
        const change=JSON.parse(data);
        const r=scene.exportRig();
        if(change.scene!==r.scene)throw Error();
        if(change.object)r.objects=[change.object];
        else if(Number.isInteger(change.light?.source)&&r.lights[change.light.source])r.lights[change.light.source]=change.light;
        else throw Error();
        scene.importRig(r)
      }
      place(v)
    }catch{notice(Error('Exemplo de iluminação inválido.'))}
}
