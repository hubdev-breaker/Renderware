// Projection and conservative frustum from the same sensor gate.
export function projectionFor(W,H,lens=[],walk=0,study=false){
  let tanX,tanY,gateScale,gateShift,viewRect;
    const dim=Math.min(W/3,H/2);
    const w=study?Math.round(dim*3):W,h=study?Math.round(dim*2):H;
    viewRect=[Math.round((W-w)/2),Math.round((H-h)/2),w,h];
    const [f,cx,cy]=lens.length?lens:[916.48,768,512];
    // A 3:2 sensor gate in study mode. Extend the view on other displays.
    const zoom=study?h/1024:Math.min(h/1024,Math.max(w/1536,h*.63/1024));
    const ease=walk*walk*(3-2*walk);
    const wide=Math.min(1.79*h,1.68*w);
    const fpx=(1-ease)*2*f*zoom+ease*wide;
    tanX=(w+Math.abs((1-ease)*2*(cx-768)*zoom))/fpx;
    tanY=(h+Math.abs((1-ease)*2*(512-cy)*zoom))/fpx;
    gateScale=[fpx/w,fpx/h];
    gateShift=[(1-ease)*2*(cx-768)*zoom/w,(1-ease)*2*(512-cy)*zoom/h];
  return {tanX,tanY,gateScale,gateShift,viewRect,width:W,height:H}
}
