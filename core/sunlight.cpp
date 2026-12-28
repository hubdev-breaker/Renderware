// Offline visibility of a finite solar disc in the receiver's existing lightmap UVs.
// Only partial coverage needs the full quadrature. No temporal or per-camera state.
#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;
struct Vec {
    float x,y,z;
    float axis(int k) const {return k==0?x:k==1?y:z;}
    Vec operator+(Vec b)const{return {x+b.x,y+b.y,z+b.z};}
    Vec operator-(Vec b)const{return {x-b.x,y-b.y,z-b.z};}
    Vec operator*(float s)const{return {x*s,y*s,z*s};}
    Vec inv()const{return {1/x,1/y,1/z};}
    float dot(Vec b)const{return x*b.x+y*b.y+z*b.z;}
    Vec cross(Vec b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    Vec unit()const{return (*this)*(1/sqrtf(max(dot(*this),1.e-30f)));}
};
struct Vertex {Vec p,n;float u,v,pad[6];};
struct Face {int i,j,k;};
struct Triangle {Vec a,e,f,center;};
struct Box {
    Vec lo{1e9,1e9,1e9},hi{-1e9,-1e9,-1e9};
    void grow(Vec p){
        lo={min(lo.x,p.x),min(lo.y,p.y),min(lo.z,p.z)};
        hi={max(hi.x,p.x),max(hi.y,p.y),max(hi.z,p.z)};
    }
    bool hit(Vec o,Vec inv)const{
        float a=(lo.x-o.x)*inv.x,b=(hi.x-o.x)*inv.x;
        float c=(lo.y-o.y)*inv.y,d=(hi.y-o.y)*inv.y;
        float e=(lo.z-o.z)*inv.z,f=(hi.z-o.z)*inv.z;
        return max({0.f,min(a,b),min(c,d),min(e,f)})<=min({max(a,b),max(c,d),max(e,f)});
    }
};
struct Node {Box box; int start,end,left,right;};
struct Tree {
    vector<Node> nodes;
    vector<Triangle> tris;
    int build(int start,int end){
        Node n{{},start,end,-1,-1};
        for(int i=start;i<end;++i){
            auto t=tris[i];n.box.grow(t.a);n.box.grow(t.a+t.e);n.box.grow(t.a+t.f);
        }
        if(end-start>6){
            Vec size=n.box.hi-n.box.lo;
            int k=size.x>size.y?0:1;if(size.z>size.axis(k))k=2;
            int mid=(start+end)/2;
            nth_element(tris.begin()+start,tris.begin()+mid,tris.begin()+end,
                [k](const auto &a,const auto &b){return a.center.axis(k)<b.center.axis(k);});
            n.left=build(start,mid);n.right=build(mid,end);
        }
        nodes.push_back(n);return int(nodes.size())-1;
    }
    bool occluded(int id,Vec o,Vec ray,Vec inv)const{
        const Node &n=nodes[id];
        if(!n.box.hit(o,inv))return false;
        if(n.left>=0)return occluded(n.left,o,ray,inv)||occluded(n.right,o,ray,inv);
        for(int i=n.start;i<n.end;i++){
            const auto &t=tris[i];
            Vec p=ray.cross(t.f),d=o-t.a;
            float det=t.e.dot(p);
            if(fabsf(det)<1e-12f)continue;
            float u=d.dot(p)/det;if(u<0||u>1)continue;
            Vec q=d.cross(t.e);float v=ray.dot(q)/det;
            if(v>=0&&u+v<=1&&t.f.dot(q)/det>0.00005f)return true;
        }
        return false;
    }
};
extern "C" void sunlight(int N,int count,Vertex *v,Face *indices,unsigned char *caster,
                        Vec *sun,float radius,unsigned char *result,int reference){
    Tree tree;
    vector<Vec> pos(N*N);
    vector<unsigned char> active(N*N);
    for(int i=0;i<count;i++){

        Face f=indices[i];Vertex a=v[f.i],b=v[f.j],c=v[f.k];
        Vec e=b.p-a.p,g=c.p-a.p;
        if(caster[i]&1)tree.tris.push_back({a.p,e,g,(a.p+b.p+c.p)*(1.f/3)});
        if(caster[i]&2)continue;
        float x0=a.u*N-.5f,y0=a.v*N-.5f;
        float ax=(b.u-a.u)*N,ay=(b.v-a.v)*N,bx=(c.u-a.u)*N,by=(c.v-a.v)*N;
        float det=ax*by-bx*ay;
        if(fabsf(det)<1e-10f)continue;
        int l=ceilf(x0+min({0.f,ax,bx})),r=floorf(x0+max({0.f,ax,bx}));
        int low=ceilf(y0+min({0.f,ay,by})),high=floorf(y0+max({0.f,ay,by}));
        for(int y=max(0,low);y<=min(N-1,high);y++)
        for(int x=max(0,l);x<=min(N-1,r);x++){
            float u=((x-x0)*by-(y-y0)*bx)/det,w=((y-y0)*ax-(x-x0)*ay)/det;
            if(u<-.00001f||w<-.00001f||u+w>1.00001f)continue;
            int j=y*N+x;
            pos[j]=a.p+e*u+g*w;
            active[j]=1;
        }
    }
    int root=tree.build(0,tree.tris.size());
    Vec L=sun->unit(),X=L.cross(fabsf(L.z)<.9f?Vec{0,0,1}:Vec{1,0,0}).unit(),Y=L.cross(X);
    // Uniform area quadrature for the disc. Probe the interior as well as
    // the perimeter so that thin blockers are less likely to be missed.
    constexpr int scout=17,samples=256;
    Vec rays[scout+samples];
    for(int i=0;i<scout+samples;i++){
        float angle=2.39996323f*i;
        float r=radius*(i==0?0.f:i<scout?sqrtf((i-.5f)/(scout-1)):sqrtf((i-scout+.5f)/samples));
        rays[i]=L+(X*cosf(angle)+Y*sinf(angle))*r;
    }
    // Independent high-sample reference on a deterministic subset of boundary texels.
    vector<Vec> control;
    if(reference){
        for(int i=0;i<reference;i++){
            double angle=2.399963229728653*i+1.2;
            float r=radius*sqrtf((i+.5f)/reference);
            control.push_back(L+(X*cosf(angle)+Y*sinf(angle))*r);
        }
    }
    #pragma omp parallel for schedule(dynamic,1024)
    for(int i=0;i<N*N;i++){
        if(!active[i])continue;
        Vec o=pos[i]+L*.00018f;
        int lit=0;
        if(reference){
            if(!result[i])continue;
            for(auto ray:control)lit+=!tree.occluded(root,o,ray,ray.inv());
            result[i]=(lit*255+reference/2)/reference;
            continue;
        }
        for(int j=0;j<scout+samples;j++){
            if(j==scout){
                if(lit==0||lit==scout){lit=lit?samples:0;break;}
                lit=0;
            }
            lit+=!tree.occluded(root,o,rays[j],rays[j].inv());
        }
        result[i]=(lit*255+samples/2)/samples;
    }
}
