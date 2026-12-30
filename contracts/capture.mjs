// A cube face is a 90-degree square frustum. A sphere completely behind
// any side plane cannot change the first hit. Include tangencies and the
// apex so quantization cannot discard a silhouette crossing a face seam.
export function touchesFace({eye,F,R,U},x,y,z,r){
  const a=x-eye[0],b=y-eye[1],c=z-eye[2];
  const depth=F[0]*a+F[1]*b+F[2]*c;
  return depth+r>=0 && Math.max(Math.abs(R[0]*a+R[1]*b+R[2]*c),
    Math.abs(U[0]*a+U[1]*b+U[2]*c))<=depth+1.415*r
}
