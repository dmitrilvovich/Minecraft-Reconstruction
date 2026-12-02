// Independent proof checker, not linked to the optimizer. Data comes only from projected
// texel polygons in Ref. For each ray group enumerate its reachable owner-or-plate
// alternatives; for each owner re-scan those alternatives under a concrete variant.
// No production factors, prefix/suffix bound arrays, pruning or search code.
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <limits>
#include <vector>
using i64=std::int64_t;
using Row=std::array<i64,16>;
constexpr i64 infinity=std::numeric_limits<i64>::max()/16;
struct Option {int cell,hit; const i64* costs; i64 least;};
extern "C" i64 conditional_bounds(int n,int groups,int width,const int* ids,const int* geom,
    const i64* rgb,const i64* plate,i64 fixed_plate,const int* legal,i64* out) {
    std::vector<Row> forced(n),delta(n);
    std::vector<Option> possible; possible.reserve(width+1);
    i64 base=fixed_plate;
    for(int g=0;g<groups;g++) {
        possible.clear();bool transparent=true;
        for(int j=0;j<width && transparent;j++) {
            int slot=g*width+j, c=ids[slot];if(c==n)break;
            int h=geom[slot]&legal[c]; if(!h)continue;
            const i64* col=rgb+16*slot;i64 best=infinity;
            for(unsigned m=h;m;m&=m-1)best=std::min(best,col[std::countr_zero(m)]);
            possible.push_back({c,h,col,best});transparent=(legal[c]&~h)!=0;
        }
        if(transparent)possible.push_back({n,0,nullptr,plate[g]});
        if(possible.size()==1) {
            const auto& p=possible.front();
            if(p.cell==n)base+=p.least;
            else for(unsigned m=legal[p.cell];m;m&=m-1){int v=std::countr_zero(m);forced[p.cell][v]+=p.costs[v];}
            continue;
        }
        i64 cheapest=infinity;
        for(const auto& p:possible)cheapest=std::min(cheapest,p.least);
        base+=cheapest;
        for(std::size_t i=0;i<possible.size();i++) {
            const auto& p=possible[i];if(p.cell==n)continue;
            i64 nearer=infinity,other=infinity;
            for(std::size_t j=0;j<possible.size();j++)if(j!=i) {
                other=std::min(other,possible[j].least);
                if(j<i)nearer=std::min(nearer,possible[j].least);
            }
            for(unsigned m=legal[p.cell];m;m&=m-1) {
                int v=std::countr_zero(m);
                i64 conditioned=p.hit&(1<<v)?std::min(nearer,p.costs[v]):other;
                delta[p.cell][v]+=conditioned-cheapest;
            }
        }
    }
    std::vector<i64> least(n,infinity);
    for(int c=0;c<n;c++){
        for(unsigned m=legal[c];m;m&=m-1)least[c]=std::min(least[c],forced[c][std::countr_zero(m)]);
        base+=least[c];
    }
    for(int c=0;c<n;c++)for(int v=0;v<16;v++)
        out[c*16+v]=(legal[c]&(1<<v))?base-least[c]+forced[c][v]+delta[c][v]:infinity;
    return base;
}
