// Deterministic GGX importance sampling. The direction kernel is shared across probes.
#include <cmath>
#include <algorithm>
#include <vector>
using namespace std;
struct V{
 float x,y,z;
 V operator+(V q)const{return {x+q.x,y+q.y,z+q.z};}
 V operator*(float s)const{return {x*s,y*s,z*s};}
};
constexpr float pi=3.14159265358979f;
extern "C" void prefilter(int w,int h,int count,V* dirs,V* radiance,int levels,float* rough,V* result){
 const int n=w*h,M=512;
 vector<V> samples(M);
 for(int l=0;l<levels;l++){
   float alpha=rough[l]*rough[l];
   float total=0;
   for(int j=0;j<M;j++){
     float t=(j+.5f)/M;
     float c=2*(1-t)/(1+(alpha*alpha-1)*t)-1;
     float r=sqrtf(max(0.f,1-c*c));
     float a=j*2.39996323f;
     samples[j]={r*cosf(a),r*sinf(a),c};
     total+=max(0.f,c);
   }
   #pragma omp parallel for num_threads(5) schedule(static)
   for(int i=0;i<n;i++){
     V N=dirs[i],sum[24]={};
     float s=sqrtf(N.x*N.x+N.y*N.y);
     V X={-N.y/s,N.x/s,0},Y={-N.z*N.x/s,-N.z*N.y/s,s};
     for(V a:samples){
       if(a.z<=0)break;
       V d=X*a.x+Y*a.y+N*a.z;
       float x=(atan2f(d.y,d.x)/(2*pi)+.5f)*w-.5f;
       float y=clamp((asinf(clamp(d.z,-1.f,1.f))/pi+.5f)*h-.5f,0.f,h-1.001f);
       int u=floorf(x),v=floorf(y);
       x-=u;y-=v;
       int A=((u+w)%w+v*w)*count,B=((u+1)%w+v*w)*count;
       int W=w*count;
       for(int p=0;p<count;p++){
         V low=radiance[A+p]*(1-x)+radiance[B+p]*x;
         V high=radiance[A+p+W]*(1-x)+radiance[B+p+W]*x;
         sum[p]=sum[p]+(low*(1-y)+high*y)*a.z;
       }
     }
     for(int p=0;p<count;p++)result[(p*levels+l)*n+i]=sum[p]*(1.f/total);
   }
 }
}
// Orthographic solar depth map. All visible shadow casters participate.
extern "C" void raster(int w,int n,V* tris,float* z){
 for(int i=0;i<n;i++,tris+=3){
  V a=tris[0],b=tris[1],c=tris[2];
  int x0=max(0,int(min({a.x,b.x,c.x}))),x1=min(w-1,int(max({a.x,b.x,c.x})));
  int y0=max(0,int(min({a.y,b.y,c.y}))),y1=min(w-1,int(max({a.y,b.y,c.y})));
  float det=(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);
  if(abs(det)<1e-8f)continue;
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
    float X=x+.5f-a.x,Y=y+.5f-a.y;
    float u=(X*(c.y-a.y)-Y*(c.x-a.x))/det,v=((b.x-a.x)*Y-(b.y-a.y)*X)/det;
    if(u>=0&&v>=0&&u+v<=1)z[y*w+x]=max(z[y*w+x],a.z+u*(b.z-a.z)+v*(c.z-a.z));
  }
 }
}
