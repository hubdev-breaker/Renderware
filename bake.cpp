// Offline visibility baker. Embree 4 C ABI. RGB = sky, sun visibility, diffuse occlusion.
#include <algorithm>
#include <vector>
#include <cmath>
#include <cstdio>
#include <cstdlib>
using namespace std;
struct V {
    float x,y,z;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(float t)const{return {x*t,y*t,z*t};}
    float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
    V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    float len()const{return sqrtf(dot(*this));}
    V unit()const{return *this*(1/max(.000001f,len()));}
};
struct Vert{V p,n;float u,v,s,t,r,g,b,k;};
struct alignas(16) Ray{V o;float near;V dir;float time,far;unsigned mask,id,flags;};
using Ptr=void*;
extern "C"{
Ptr rtcNewDevice(const char*);
Ptr rtcNewScene(Ptr);
Ptr rtcNewGeometry(Ptr,int);
void rtcSetSharedGeometryBuffer(Ptr,int,unsigned,int,const void*,size_t,size_t,size_t);
void rtcCommitGeometry(Ptr);
unsigned rtcAttachGeometry(Ptr,Ptr);
void rtcCommitScene(Ptr);
void rtcOccluded1(Ptr,Ray*,void*);
}
Ptr scene;
template<class T>vector<T> load(const char* path){
    FILE*f=fopen(path,"rb");if(!f)abort();
    fseek(f,0,SEEK_END);vector<T> a(ftell(f)/sizeof(T));rewind(f);
    if(fread(a.data(),sizeof(T),a.size(),f)!=a.size())abort();
    fclose(f);return a;
}
bool clear(V o,V d,float dist){
    Ray r{o,.0003f,d,0,dist,~0u,0,0};rtcOccluded1(scene,&r,nullptr);return r.far>0;
}
constexpr int N=4096;
struct Pixel{V p,n;};
Pixel tex[N*N];
unsigned char rgb[N*N][3];
void raster(Vert a,Vert b,Vert c){
    float x=a.u*N-.5f,y=a.v*N-.5f,dx=(b.u-a.u)*N,dy=(b.v-a.v)*N,
        ex=(c.u-a.u)*N,ey=(c.v-a.v)*N,det=dx*ey-ex*dy;
    if(fabs(det)<1e-9||a.k==7)return;
    V ab=b.p-a.p,ac=c.p-a.p,normal=ab.cross(ac).unit();
    for(int j=ceil(y+min({0.f,dy,ey}));j<=y+max({0.f,dy,ey});j++)
    for(int i=ceil(x+min({0.f,dx,ex}));i<=x+max({0.f,dx,ex});i++){
        float u=((i-x)*ey-(j-y)*ex)/det,v=(dx*(j-y)-dy*(i-x))/det,w=1-u-v;
        if(min({u,v,w})<-.0001f)continue;
        V n=(a.n*w+b.n*u+c.n*v).unit();
        if(n.len()<.1)n=normal;
        tex[j*N+i]={a.p+ab*u+ac*v,n};
    }
}
int main(int argc,char**argv){
    int samples=argc>1?atoi(argv[1]):24;
    if(samples<1)return 1;
    auto verts=load<Vert>("out/mesh");auto idx=load<unsigned>("out/index");
    vector<unsigned> tris;
    for(size_t i=0;i<idx.size();i+=3){
        auto a=verts[idx[i]],b=verts[idx[i+1]],c=verts[idx[i+2]];
        if(a.k==7)continue;
        raster(a,b,c);tris.insert(tris.end(),idx.begin()+i,idx.begin()+i+3);
    }
    Ptr dev=rtcNewDevice(nullptr);scene=rtcNewScene(dev);Ptr geo=rtcNewGeometry(dev,0);
    rtcSetSharedGeometryBuffer(geo,1,0,0x9003,verts.data(),0,sizeof(Vert),verts.size());
    rtcSetSharedGeometryBuffer(geo,0,0,0x5003,tris.data(),0,12,tris.size()/3);
    rtcCommitGeometry(geo);rtcAttachGeometry(scene,geo);rtcCommitScene(scene);
    puts("Tracing");fflush(stdout);
    #pragma omp parallel for schedule(dynamic,512)
    for(int i=0;i<N*N;i++){
        auto [p,n]=tex[i]; if(n.dot(n)<.1f)continue;
        unsigned seed=(i+1)*71323u;
        auto rand01=[&](){seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;return (seed>>8)*(1.f/16777216.f);};
        V o=p+n*.0017f, U=n.cross(abs(n.z)<.85f?V{0,0,1}:V{0,1,0}).unit(),W=n.cross(U);
        bool room=p.y>7.55f;
        V win={room?-2.87f:-1.418f,room?12.455f:5.235f,1.73f};
        V sun=V{-1,.342f,.549f}.unit();
        float sky=0,direct=0,ao=0;
        float a=rand01(),b=rand01(),h=rand01();
        for(int j=0;j<samples;j++){
            float r=(j+a)/samples,t=(j*.618034f+b);t-=floorf(t);
            V d=win+V{(float)0,(r-.5f)*2.17f,(t-.5f)*1.66f}-o;
            float dist=d.len();d=d.unit();
            float cost=max(0.f,n.dot(d));
            if(cost>0&&clear(o,d,dist))sky+=cost*abs(d.x)*3.6f/(dist*dist+.12f);
            float phase=(t+h)*6.283185f;
            V disk=U*(cosf(phase)*sqrtf(r))+W*(sinf(phase)*sqrtf(r));
            if(clear(o,disk+n*sqrtf(1-r),.035f+.76f*rand01()*rand01()))ao++;
            if(n.dot(sun)>0 && p.z<2.57 && p.y>win.y-4.7 && p.y<win.y+1.2){
                V L=sun+V{0,.006f*(r-.5f),.006f*(t-.5f)};
                if(clear(o,L,10))direct++;
            }
        }
        rgb[i][0]=min(255.f,255*sqrtf(sky/samples/2.2f));
        rgb[i][1]=255*direct/samples;
        rgb[i][2]=255*ao/samples;
    }
    FILE*f=fopen("out/light","wb");fwrite(rgb,1,sizeof(rgb),f);fclose(f);
}
