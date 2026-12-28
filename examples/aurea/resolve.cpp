// Joint multi-scale filter on linear Cycles lighting. Leave reflectance and emission sharp.
#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;
struct RGB{
 float r,g,b;
 RGB operator+(RGB x)const{return {r+x.r,g+x.g,b+x.b};}
 RGB operator-(RGB x)const{return {r-x.r,g-x.g,b-x.b};}
 RGB operator*(float t)const{return {r*t,g*t,b*t};}
 RGB operator*(RGB x)const{return {r*x.r,g*x.g,b*x.b};}
 float energy()const{return .2126f*r+.7152f*g+.0722f*b;}
 float len2()const{return r*r+g*g+b*b;}
};
struct Sample{RGB diff,spec;};
static float sq(float t){return t*t;}
extern "C" void resolve(int w,int h,RGB* beauty,RGB* albedo,RGB* direct,RGB* indirect,RGB* emit,RGB* normal,RGB* depth){
 int n=w*h;
 vector<Sample> s(n),b(n);
 for(int i=0;i<n;i++){
   RGB d=direct[i]+indirect[i];
   s[i]={d,beauty[i]-emit[i]-albedo[i]*d};
 }
 // B-spline à trous. The early passes estimate local mean light and reject
 // outlier samples. Later passes are edge-aware in both light and geometry.
 const float W[]={6,4,1};
 for(int step: {1,2,4,8}){
  #pragma omp parallel for schedule(static) num_threads(4)
  for(int i=0;i<n;i++){
   int u=i%w,v=i/w;
   auto a=s[i];float d=max(.0f,a.diff.energy()),g=max(.0f,a.spec.energy());
   RGB D={},G={}; float sd=0,sg=0;
   for(int y=-2;y<=2;y++)for(int x=-2;x<=2;x++){
    int X=u+x*step,Y=v+y*step;
    if(X<0||X>=w||Y<0||Y>=h)continue;
    int j=X+w*Y;
    float dn=(normal[i]-normal[j]).len2();
    float dz=(depth[i].r-depth[j].r)/(.001f+depth[i].r);
    if(dn>.32f||abs(dz)>.021f*step)continue;
    float da=(albedo[i]-albedo[j]).len2()/(.006f+albedo[i].len2()+albedo[j].len2());
    float geo=W[abs(y)]*W[abs(x)]/(1.f+dn*36.f+sq(150.f*dz/step)+da*6.f);
    float e=max(0.f,s[j].diff.energy()),r=max(0.f,s[j].spec.energy());
    float l=(d-e)/(.06f+d+e),m=(g-r)/(.012f+g+r);
    float kd=step==1?1.2f:step==2?4.f:step==4?8.f:12.f;
    float kg=step==1?1.f:step==2?3.5f:step==4?7.f:15.f;
    float wd=geo/(1+sq(sq(kd*l)));
    float wg=geo/((1+sq(sq(kg*m)))*(1+dn*80.f+da*10.f));
    D=D+s[j].diff*wd;sd+=wd;G=G+s[j].spec*wg;sg+=wg;
   }
   b[i]={D*(1.f/sd),G*(1.f/sg)};
  }
  s.swap(b);
 }
 for(int i=0;i<n;i++)beauty[i]=s[i].diff*albedo[i]+s[i].spec+emit[i];
}
