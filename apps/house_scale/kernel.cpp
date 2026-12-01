// Dynamic ordered first-hit groups. Scores fit int64 for a 640x480 RGB8 frame;
// no world counts enter this kernel. Python owns unbounded counts and certificates.
#include <algorithm>
#include <array>
#include <cstdint>
#include <limits>
#include <vector>
using I=int64_t;
constexpr I INF=I(1)<<57;
constexpr int S=13,V=16;
static constexpr int off[]={0,1,2,3,4,5,6,7,11,12,13,14,15,16};
struct Input {
 int n,g;const int* ptr;const int* cell;const int* hit;const I* cost;const I* bg;
 I val(int e,int v) const{return cost[e*V+v];}
};
extern "C" I hs_exact(int n,int g,const int* ptr,const int* cell,const int* hit,const I* cost,const I* bg,I constant,const int* state,int* variants){
 Input t{n,g,ptr,cell,hit,cost,bg};std::vector<std::array<I,V>> sums(n);
 for(int j=0;j<g;j++){int e=ptr[j];for(;e<ptr[j+1];e++){int c=cell[e],s=state[c];if(hit[e]&(1<<s)){
     for(int v=off[s];v<off[s+1];v++)sums[c][v]+=t.val(e,v);
     break;}}
   if(e==ptr[j+1])constant+=bg[j];}
 for(int c=0;c<n;c++){int s=state[c];auto i=std::min_element(sums[c].begin()+off[s],sums[c].begin()+off[s+1]);
     variants[c]=int(i-sums[c].begin())-off[s];constant+=*i;}return constant;
}
extern "C" void hs_bounds(int n,int g,const int* ptr,const int* cell,const int* hit,const I* cost,const I* bg,I constant,const int* dom,I* out,I* cond,I* impact){
 Input t{n,g,ptr,cell,hit,cost,bg};std::vector<std::array<I,V>> fixed(n),extra(n);
 std::vector<I> fm(n);std::vector<std::array<int,S>> choice(n);std::vector<int> uncertain;
 I low=constant,upper=constant;
 for(int j=0;j<g;j++){int e=ptr[j];while(e<ptr[j+1]&&!(dom[cell[e]]&hit[e]))e++;
   if(e==ptr[j+1]){low+=bg[j];upper+=bg[j];continue;}
   int c=cell[e];if(!(dom[c]&~hit[e])){for(int v=0;v<V;v++)fixed[c][v]+=t.val(e,v);}
   else uncertain.push_back(j);
 }
 for(int c=0;c<n;c++){I f=INF,u=0;impact[c]=0;
    for(int s=0;s<S;s++)if(dom[c]&(1<<s)){auto it=std::min_element(fixed[c].begin()+off[s],fixed[c].begin()+off[s+1]);f=std::min(f,*it);u=std::max(u,*it);choice[c][s]=int(it-fixed[c].begin());}
    fm[c]=f;low+=f;upper+=u;impact[c]=u-f;
 }
 std::vector<I> suffix,near;
 for(int j:uncertain){
    int a=ptr[j],b=ptr[j+1],k=b-a;suffix.resize(k+1);near.resize(k);suffix[k]=bg[j];
    for(int i=k-1;i>=0;i--){int e=a+i,c=cell[e];I own=INF;
        for(int s=0;s<S;s++)if((dom[c]&hit[e])&(1<<s))for(int v=off[s];v<off[s+1];v++)own=std::min(own,t.val(e,v));
        near[i]=own;suffix[i]=std::min(own,(dom[c]&~hit[e])?suffix[i+1]:INF);}
    I base=suffix[0],prefix=INF,up=0;low+=base;bool reach=true;
    for(int i=0;i<k && reach;i++){int e=a+i,c=cell[e];I mx=base;
        for(int s=0;s<S;s++)if(dom[c]&(1<<s)){
            bool hits=hit[e]&(1<<s);if(hits)up=std::max(up,t.val(e,choice[c][s]));
            for(int v=off[s];v<off[s+1];v++){I value=std::min(prefix,hits?t.val(e,v):suffix[i+1]);extra[c][v]+=value-base;mx=std::max(mx,value);}
        }
        if(dom[c]&(dom[c]-1))impact[c]+=mx-base+(!!(dom[c]&hit[e]));
        prefix=std::min(prefix,near[i]);reach=dom[c]&~hit[e];
    }
    if(reach)up=std::max(up,bg[j]);
    upper+=up;
 }
 I strong=low;
 for(int c=0;c<n;c++){I m=INF;
    for(int s=0;s<S;s++){I z=INF;if(dom[c]&(1<<s)){
        for(int v=off[s];v<off[s+1];v++)z=std::min(z,fixed[c][v]+extra[c][v]);
        z+=low-fm[c];m=std::min(m,z);}
        cond[c*S+s]=z;}
    strong=std::max(strong,m);
 } out[0]=strong;out[1]=upper;
}
// A batched exact scorer for exhaustive acceptance tests; the search never uses this entry.
extern "C" void hs_many(int n,int g,const int* ptr,const int* cell,const int* hit,
                        const I* cost,const I* bg,I constant,int count,const int* states,I* values){
    std::vector<int> variants(n);
    for(int i=0;i<count;++i)
        values[i]=hs_exact(n,g,ptr,cell,hit,cost,bg,constant,states+size_t(i)*n,variants.data());
}
