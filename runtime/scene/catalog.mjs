// Only material properties and dimensions cross the inspection boundary.
export function catalogFor(data){
  const {draws,catalog,materials,side,surfaceLayout}=data;
  const rows=catalog.map(({label,slots,extent},i)=>({
    label,slots,extent,triangles:draws[i][1]/3
  }));
  function material(i,slot){
    if(!rows[i]||!Object.hasOwn(rows[i].slots,slot))return;
    const m=materials[draws[i][6]==='local'?'local':'main'][slot];
    if(!m)return;
    const q=m.principled||{};
    return {rough:m.rough??q.rough??0,metal:q.metal,ior:q.ior,anisotropy:q.anisotropy,
      subsurface:q.subsurface,coat:q.coat,transmission:q.transmission,color:q.color?.slice(0,3),
      texture:m.tile>=0&&!(m.gamma===0&&m.gain===0)?side:0,metalMap:m.rmTile!=null,
      F0:m.F0,recipe:m.recipe,finishSide:surfaceLayout[0],threads:m.surfaceDetail?.[0],emit:m.emit}
  }
  return {rows,material}
}
