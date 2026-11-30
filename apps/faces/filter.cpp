// Screen box filter on a single owning face. Inverse project the four corners
// into texture space, clip there, then integrate projected SCREEN area. A UV
// parallelogram approximation or UV-area average is incorrect in perspective.
#include <algorithm>
#include <array>
#include <cmath>
#include <stdexcept>
using D=double;
struct P{D x{},y{};};
using Poly=std::array<P,20>;
static P transform(const D* m,P p){
    D w=m[6]*p.x+m[7]*p.y+m[8];
    if(w<=1e-13)throw std::domain_error("horizon");
    return {(m[0]*p.x+m[1]*p.y+m[2])/w,(m[3]*p.x+m[4]*p.y+m[5])/w};
}
static int clip(Poly& p,int n,int axis,D bound,bool lower){
    if(!n)return 0;
    Poly q;int k=0;
    auto val=[&](P v){return (axis?v.y:v.x)-bound;};
    P a=p[n-1];D av=val(a);bool ain=lower?av>=0:av<=0;
    for(int j=0;j<n;j++){
        P b=p[j];D bv=val(b);bool bin=lower?bv>=0:bv<=0;
        if(ain!=bin){D t=av/(av-bv);q[k++]={a.x+t*(b.x-a.x),a.y+t*(b.y-a.y)};}
        if(bin)q[k++]=b;
        a=b;av=bv;ain=bin;
    }
    std::copy_n(q.begin(),k,p.begin());return k;
}
static int box(Poly& p,int n,double l,double t,double r,double b){
    n=clip(p,n,0,l,true);n=clip(p,n,0,r,false);
    n=clip(p,n,1,t,true);return clip(p,n,1,b,false);
}
static int bin(D x){D k=std::round(x);if(std::abs(x-k)<1e-9)x=k;return std::clamp((int)std::floor(x),0,15);}
extern "C" int mf_sample(int foot,int n,const int* xs,const int* ys,const D* h,const D* inv,
                        const D* rect,const unsigned char* tex,D* out){
    try{for(int k=0;k<n;k++){
        D x=xs[k],y=ys[k];D* rgb=out+3*k;
        if(!foot){P p=transform(inv,{x+.5,y+.5});const auto* t=tex+3*(16*bin(p.y)+bin(p.x));
            for(int c=0;c<3;c++)rgb[c]=t[c];
            continue;}
        Poly p;p[0]=transform(inv,{x,y});p[1]=transform(inv,{x+1,y});
        p[2]=transform(inv,{x+1,y+1});p[3]=transform(inv,{x,y+1});
        int count=box(p,4,rect[0],rect[1],rect[2],rect[3]);if(count<3)return 1;
        D l=16,r=0,t=16,b=0;for(int i=0;i<count;i++){l=std::min(l,p[i].x);r=std::max(r,p[i].x);
            t=std::min(t,p[i].y);b=std::max(b,p[i].y);}
        D total=0;rgb[0]=rgb[1]=rgb[2]=0;
        for(int j=std::max(0,(int)std::floor(t));j<std::min(16,(int)std::ceil(b));j++)
          for(int i=std::max(0,(int)std::floor(l));i<std::min(16,(int)std::ceil(r));i++){
            Poly q=p;int m=box(q,count,i,j,i+1,j+1);if(m<3)continue;
            P a=transform(h,q[0]),u=transform(h,q[1]);D area=0;
            for(int v=2;v<m;v++){P b1=transform(h,q[v]);area+=(u.x-a.x)*(b1.y-a.y)-(u.y-a.y)*(b1.x-a.x);u=b1;}
            area=std::abs(area);total+=area;auto* col=tex+3*(16*j+i);
            for(int c=0;c<3;c++)rgb[c]+=area*col[c];
        }
        if(total<1e-13)return 2;
        for(int c=0;c<3;c++)rgb[c]/=total;
    }}catch(const std::exception&){return 3;}
    return 0;
}
