// Exact four-variable search. Scores are integer numerators of twice RGB8 Huber.
#include <algorithm>
#include <array>
#include <bit>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <limits>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>

namespace {
using U = std::uint64_t;
using Domain = std::array<unsigned,4>;
using Scene = std::array<int,4>;
using Clock = std::chrono::steady_clock;
constexpr int P=96*96, S=13, V=16, N=S*S*S*S, BG=4*S;
constexpr U inf=std::numeric_limits<U>::max();
int first(unsigned m) { return std::countr_zero(m); }
bool single(unsigned m) { return std::has_single_bit(m); }
int id(const Scene& a) { return ((a[0]*S+a[1])*S+a[2])*S+a[3]; }
Scene representative(const Domain& d) { return {first(d[0]),first(d[1]),first(d[2]),first(d[3])}; }
int volume(const Domain& d) { int n=1; for (auto m:d) n*=std::popcount(m); return n; }
template<class F> void each_scene(const Domain& d, F f) {
    Scene a{};
    auto rec=[&](auto&& self,int c)->void{
        if(c==4){f(a);return;}
        for(auto m=d[c];m;m&=m-1){a[c]=first(m);self(self,c+1);}
    }; rec(rec,0);
}
unsigned loss(const std::uint8_t* rgb, const std::uint8_t* obs, unsigned w) {
    unsigned e=0;
    for(int j=0;j<3;j++){int t=std::abs(int(rgb[j])-int(obs[j]));e+= t<=8?t*t:16*t-64;}
    return e*w;
}
double sec(Clock::time_point t){return std::chrono::duration<double>(Clock::now()-t).count();}

struct Group {
    Domain hits{};  // each bit is a legal state that hits on EVERY ray of this group
    unsigned n=0,mass=0;
    U plate=0;
    std::array<std::array<U,V>,4> score{}; // actual coherent variant sums
    std::array<U,BG+1> one{};             // relaxed (per-ray variant) sums
    std::vector<unsigned> pixel_min;      // [cell/state or background][pixel]
    std::unordered_map<U,U> cache;
    U relaxed(U options){
        if(std::has_single_bit(options))return one[std::countr_zero(options)];
        if(auto it=cache.find(options);it!=cache.end())return it->second;
        std::vector<unsigned> best(n,std::numeric_limits<unsigned>::max());
        for(U m=options;m;m&=m-1){
            const auto* a=pixel_min.data()+std::countr_zero(m)*n;
            for(unsigned i=0;i<n;i++)best[i]=std::min(best[i],a[i]);
        }
        U sum=0; for(auto v:best)sum+=v;
        cache.emplace(options,sum);return sum;
    }
};

struct Problem {
    std::vector<Group> groups;
    std::array<int,S+1> off{};
    Problem(const std::uint8_t* depth,const std::uint8_t* rgb,const std::int32_t* offsets,
            const std::uint8_t* bg,const std::uint8_t* obs,const std::uint8_t* weight){
        std::copy_n(offsets,S+1,off.begin());
        if(off[0]!=0 || off[S]!=V)throw std::invalid_argument("variant ledger");
        for(int s=0;s<S;s++)if(off[s]>=off[s+1])throw std::invalid_argument("variant offsets");
        std::map<Domain,std::vector<int>> buckets;
        for(int p=0;p<P;p++)if(weight[p]){
            Domain h{}; int last=0;
            for(int c=0;c<4;c++){
                int distance=0;
                for(int s=0;s<S;s++)if(auto d=depth[(c*S+s)*P+p]){
                    if(distance && distance!=d)throw std::invalid_argument("state-dependent face order");
                    distance=d;h[c]|=1u<<s;
                }
                if(distance && distance<=last)throw std::invalid_argument("unordered intersecting cells");
                if(distance)last=distance;
            }
            buckets[h].push_back(p);
        }
        for(const auto& [hits,pixels]:buckets){
            Group g; g.hits=hits;g.n=static_cast<unsigned>(pixels.size());
            g.pixel_min.resize((BG+1)*g.n);
            for(unsigned i=0;i<g.n;i++){
                int p=pixels[i];const auto* o=obs+3*p;
                unsigned w=weight[p];g.mass+=w;
                auto e=loss(bg+3*p,o,w);g.plate+=e;g.one[BG]+=e;g.pixel_min[BG*g.n+i]=e;
                for(int c=0;c<4;c++)for(auto m=hits[c];m;m&=m-1){
                    int s=first(m),key=c*S+s;
                    unsigned lo=std::numeric_limits<unsigned>::max();
                    for(int v=off[s];v<off[s+1];v++){
                        auto vcost=loss(rgb+3*((c*V+v)*P+p),o,w);
                        g.score[c][v]+=vcost;lo=std::min(lo,vcost);
                    }
                    g.one[key]+=lo;g.pixel_min[key*g.n+i]=lo;
                }
            }
            groups.push_back(std::move(g));
        }
    }
    // Per-ray suffix hit/miss recurrence: feasible first hits until a mandatory hit,
    // plus the plate only if the entire suffix can miss. The minimum is PER PIXEL.
    U lower(const Domain& d){
        U total=0;
        for(auto& g:groups){
            U options=0; bool reach=true;
            for(int c=0;c<4 && reach;c++){
                options|=U(g.hits[c]&d[c])<<(c*S);
                reach=(d[c]&~g.hits[c])!=0;
            }
            if(reach)options|=U(1)<<BG;
            total+=g.relaxed(options);
        }
        return total;
    }
    // Score a full scene, minimizing the summed visible-pixel cost of one
    // coherent variant per cell. Owner is constant within each incidence group.
    U exact(const Scene& a)const{
        U total=0; std::array<std::array<U,V>,4> sum{};
        for(const auto& g:groups){
            int c=0;while(c<4 && !(g.hits[c]&(1u<<a[c])))++c;
            if(c==4){total+=g.plate;continue;}
            for(int v=off[a[c]];v<off[a[c]+1];v++)sum[c][v]+=g.score[c][v];
        }
        for(int c=0;c<4;c++)
            total+=*std::min_element(sum[c].begin()+off[a[c]],sum[c].begin()+off[a[c]+1]);
        return total;
    }
    // If no non-singleton can own a scored ray, every completion has exactly
    // the same visible cell, state and available coherent variants on every ray.
    int branch_cell(const Domain& d)const{
        std::array<U,4> impact{};
        for(const auto& g:groups)for(int c=0;c<4;c++){
            if(!single(d[c]) && (g.hits[c]&d[c]))impact[c]+=g.mass;
            if(!(d[c]&~g.hits[c]))break;
        }
        auto it=std::max_element(impact.begin(),impact.end());
        return *it ? int(it-impact.begin()) : -1;
    }
};

struct Search {
    Problem& p; bool audit;
    std::vector<U> memo=std::vector<U>(N,inf);
    std::vector<bool> winners=std::vector<bool>(N,false);
    Clock::time_point start=Clock::now();
    U best=inf;int nodes=0,pruned=0,pruned_worlds=0,uniform=0,closed_worlds=0,leaves=0,
        evals=0,bounds=0,seed_id=-1,updates=0;
    double first_witness=-1,improvement=-1,opt_time=-1,cert=-1;
    U seed=0;
    std::ostringstream trace;
    Search(Problem& problem,bool auditing):p(problem),audit(auditing){}
    U score(const Scene& a){auto& v=memo[id(a)];if(v==inf){v=p.exact(a);++evals;}return v;}
    void accept(const Scene& a,U value){
        if(value<best){
            if(updates==1)improvement=sec(start);
            ++updates;opt_time=sec(start);best=value;
            std::fill(winners.begin(),winners.end(),false);
        }
        if(value==best)winners[id(a)]=true;
    }
    void record(const Domain& d,U lb,U upper,char act,U detail){
        if(audit)trace<<'['<<d[0]<<','<<d[1]<<','<<d[2]<<','<<d[3]<<','<<lb<<','<<upper
            <<",\""<<act<<"\","<<detail<<"],";
    }
    U bound(const Domain& d){++bounds;return p.lower(d);}
    void visit(const Domain& d,U lb){
        ++nodes; U upper=best;
        if(lb>upper){++pruned;pruned_worlds+=volume(d);record(d,lb,upper,'p',0);return;}
        int c=p.branch_cell(d);
        if(c<0){
            Scene a=representative(d);U value=score(a);
            int n=volume(d); if(n==1)++leaves;else ++uniform;
            closed_worlds+=n;record(d,lb,upper,n==1?'l':'u',value);accept(a,value);
            if(n>1 && value==best)each_scene(d,[&](const Scene& b){winners[id(b)]=true;});
            return;
        }
        record(d,lb,upper,'b',c);
        std::vector<std::pair<U,int>> children;
        for(auto m=d[c];m;m&=m-1){
            int s=first(m);Domain child=d;child[c]=1u<<s;
            // At singletons don't hide a complete-scene evaluation in the ordering heuristic.
            children.emplace_back(volume(child)==1?lb:bound(child),s);
        }
        std::sort(children.begin(),children.end());
        for(auto [lo,s]:children){Domain child=d;child[c]=1u<<s;visit(child,lo);}
    }
    std::string solve(const Domain& d,int enumeration,double prep){
        start=Clock::now();
        auto initial=representative(d);seed_id=id(initial);seed=score(initial);accept(initial,seed);
        first_witness=sec(start);
        if(enumeration)each_scene(d,[&](const Scene& a){++nodes;++leaves;++closed_worlds;accept(a,score(a));});
        else visit(d,bound(d));
        cert=sec(start);
        if(pruned_worlds+closed_worlds!=volume(d))throw std::logic_error("incomplete cover");
        std::ostringstream j;j.precision(15);
        j<<"{\"best_cost2\":"<<best<<",\"scene_ids\":[";
        bool comma=false;for(int i=0;i<N;i++)if(winners[i]){if(comma)j<<',';j<<i;comma=true;}
        j<<"],\"seed_id\":"<<seed_id<<",\"seed_cost2\":"<<seed
         <<",\"counters\":{\"nodes\":"<<nodes<<",\"exact_scenes\":"<<evals
         <<",\"pruned_branches\":"<<pruned<<",\"pruned_worlds\":"<<pruned_worlds
         <<",\"closed_worlds\":"<<closed_worlds<<",\"uniform_boxes\":"<<uniform
         <<",\"singleton_closures\":"<<leaves<<",\"bound_calls\":"<<bounds
         <<",\"strict_incumbents\":"<<updates<<",\"ray_groups\":"<<p.groups.size()
         <<"},\"seconds\":{\"group_preparation\":"<<prep<<",\"first_witness\":"<<first_witness
         <<",\"first_improvement\":"; if(improvement<0)j<<"null"; else j<<improvement;
        j<<",\"first_optimal_witness\":"<<opt_time<<",\"certified\":"<<cert<<"}";
        if(audit){auto t=trace.str();if(!t.empty())t.pop_back();j<<",\"trace\":["<<t<<"]";}
        if(enumeration==2){
            j<<",\"complete_scores\":[";
            for(int i=0;i<N;i++){if(i)j<<',';if(memo[i]==inf)j<<-1;else j<<memo[i];}
            j<<']';
        }
        j<<"}";return j.str();
    }
};
} // namespace

// Fixed-shape internal ABI; Python checks/owns the contiguous buffers. Result is
// borrowed until the next call on this thread. Search has no file or network I/O.
extern "C" const char* fc_solve(const std::uint8_t* depths,const std::uint8_t* rgb,
    const std::int32_t* offsets,const std::uint8_t* plate,const std::uint8_t* obs,
    const std::uint8_t* weights,const std::uint16_t* masks,int exhaustive,int trace){
    static thread_local std::string result;
    try {
        Domain d{};
        for(int i=0;i<4;i++){d[i]=masks[i];if(!d[i] || d[i]>=1u<<S)throw std::invalid_argument("domain");}
        auto t=Clock::now(); Problem p(depths,rgb,offsets,plate,obs,weights);
        Search s(p,trace!=0);result=s.solve(d,exhaustive,sec(t));
    } catch(const std::exception& ex){result=std::string("{\"error\":\"")+ex.what()+"\"}";}
    return result.c_str();
}
