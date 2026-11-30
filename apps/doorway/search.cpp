// Generalize the historical search without changing its frozen translation unit.
// The original Group::relaxed, loss, timing and bit operations are reused verbatim.
// Four is a local ray-overlap capacity here, never a cap on the number of variables.
#include "../four_cell/search.cpp"
#include <numeric>
namespace doorway {
using Box=std::vector<unsigned>;
using Choice=std::vector<int>;
U size(const Box& d){
    U n=1;
    for(auto m:d){if(!m || m>=1u<<S || n>inf/std::popcount(m))throw std::invalid_argument("domain volume");
        n*=std::popcount(m);}
    return n;
}
Choice witness(const Box& d){Choice a; for(auto m:d)a.push_back(first(m));return a;}
template<class T> std::string array(const std::vector<T>& a){
    std::ostringstream out;out<<"[";bool sep=false;for(auto v:a){if(sep)out<<",";out<<v;sep=true;}return out.str()+"]";
}
struct Local { Group g; Choice cells; };
struct Factors {
    int cells; U constant; std::array<int,S+1> off{};
    std::vector<Local> groups;
    Factors(int n,int p,const uint8_t* z,const uint8_t* rgb,const int32_t* offsets,
            const uint8_t* bg,const uint8_t* obs,const uint8_t* weights,U outside):cells(n),constant(outside){
        std::copy_n(offsets,S+1,off.begin());
        if(off[0] || off[S]!=V)throw std::invalid_argument("variant count");
        for(int s=0;s<S;s++)if(off[s]>=off[s+1])throw std::invalid_argument("variant ledger");
        using Key=std::vector<std::pair<int,unsigned>>;
        std::map<Key,std::vector<int>> buckets;
        for(int j=0;j<p;j++)if(weights[j]){
            std::vector<std::pair<int,std::pair<int,unsigned>>> order;
            for(int c=0;c<n;c++){
                unsigned hits=0;int dist=0;
                for(int s=0;s<S;s++){
                    auto d=z[(c*S+s)*p+j];if(!d)continue;
                    if(dist && dist!=d)throw std::invalid_argument("state-dependent surface distance");
                    dist=d;hits|=1u<<s;
                }
                if(hits)order.push_back({dist,{c,hits}});
            }
            if(order.empty()){constant+=loss(bg+3*j,obs+3*j,weights[j]);continue;}
            if(order.size()>4)throw std::invalid_argument("more than four potential owners on one scored ray");
            std::sort(order.begin(),order.end());
            Key key;int last=0;
            for(auto [d,k]:order){if(d<=last)throw std::invalid_argument("unresolved depth tie");
                key.push_back(k);last=d;}
            buckets[key].push_back(j);
        }
        for(const auto& [key,pix]:buckets){
            Local entry;auto& g=entry.g;g.n=pix.size();g.pixel_min.resize((BG+1)*g.n);
            for(unsigned k=0;k<key.size();k++){entry.cells.push_back(key[k].first);g.hits[k]=key[k].second;}
            for(unsigned i=0;i<g.n;i++){
                int j=pix[i];auto w=weights[j];const auto* o=obs+3*j;g.mass+=w;
                auto e=loss(bg+3*j,o,w);g.plate+=e;g.one[BG]+=e;g.pixel_min[BG*g.n+i]=e;
                for(unsigned k=0;k<key.size();k++)for(unsigned m=g.hits[k];m;m&=m-1){
                    int s=first(m),code=k*S+s,c=key[k].first;
                    unsigned low=std::numeric_limits<unsigned>::max();
                    for(int v=off[s];v<off[s+1];v++){
                        auto value=loss(rgb+3*((c*V+v)*p+j),o,w);
                        g.score[k][v]+=value;low=std::min(value,low);
                    }
                    g.one[code]+=low;g.pixel_min[code*g.n+i]=low;
                }
            }
            groups.push_back(std::move(entry));
        }
    }
    U bound(const Box& d){
        U total=constant;
        for(auto& [g,cs]:groups){
            U options=0;bool reach=true;
            for(unsigned k=0;k<cs.size() && reach;k++){
                auto m=d[cs[k]];options|=U(m&g.hits[k])<<(k*S);reach=m&~g.hits[k];
            }
            if(reach)options|=U(1)<<BG;
            total+=g.relaxed(options);
        }return total;
    }
    U exact(const Choice& a)const{
        U total=constant;std::vector<std::array<U,V>> sums(cells);
        for(const auto& [g,cs]:groups){
            unsigned k=0;while(k<cs.size() && !(g.hits[k]&(1u<<a[cs[k]])))k++;
            if(k==cs.size()){total+=g.plate;continue;}
            int c=cs[k],s=a[c];for(int v=off[s];v<off[s+1];v++)sums[c][v]+=g.score[k][v];
        }
        for(int c=0;c<cells;c++)total+=*std::min_element(sums[c].begin()+off[a[c]],sums[c].begin()+off[a[c]+1]);
        return total;
    }
    int branch(const Box& d)const{
        std::vector<U> impact(cells);
        for(const auto& [g,cs]:groups)for(unsigned k=0;k<cs.size();k++){
            int c=cs[k];if(!single(d[c]) && (g.hits[k]&d[c]))impact[c]+=g.mass;
            if(!(d[c]&~g.hits[k]))break;
        }
        auto it=std::max_element(impact.begin(),impact.end());return *it?int(it-impact.begin()):-1;
    }
};
struct SearchN {
    Factors& f;
    Clock::time_point t;
    U best=inf, upper0=0,nodes=0,prunes=0,pruned=0,closed=0,term=0,uniform=0,bounds=0;
    double first_t=0,optimal_t=0;
    std::vector<Box> winners;std::map<Choice,U> memo;std::ostringstream trace;bool logged;
    SearchN(Factors& p,bool tr):f(p),logged(tr){}
    U score(const Choice& a){
        auto [it,inserted]=memo.try_emplace(a,0);if(inserted)it->second=f.exact(a);return it->second;
    }
    U lb(const Box& d){bounds++;return f.bound(d);}
    void log(const Box& d,U lower,U upper,char action,U detail){
        if(logged)trace<<"["<<array(d)<<","<<lower<<","<<upper<<",\""<<action<<"\","<<detail<<"],";
    }
    void visit(const Box& d,U lo){
        nodes++;U n=size(d),upper=best;
        if(lo>upper){prunes++;pruned+=n;log(d,lo,upper,'p',0);return;}
        int c=f.branch(d);
        if(c<0){
            U v=score(witness(d));if(v<lo)throw std::logic_error("invalid bound");
            if(v<best){best=v;winners.clear();optimal_t=sec(t);}
            if(v==best)winners.push_back(d);
            closed+=n;term++;uniform+=n>1;log(d,lo,upper,n==1?'l':'u',v);return;
        }
        log(d,lo,upper,'b',c);
        std::vector<std::pair<U,int>> children;
        for(auto m=d[c];m;m&=m-1){auto s=first(m);auto b=d;b[c]=1u<<s;
            children.emplace_back(size(b)==1?lo:lb(b),s);}
        std::sort(children.begin(),children.end());
        for(auto [v,s]:children){auto b=d;b[c]=1u<<s;visit(b,v);}
    }
    std::string run(const Box& d,double prep){
        U worlds=size(d);t=Clock::now();best=upper0=score(witness(d));first_t=optimal_t=sec(t);
        visit(d,lb(d));double cert=sec(t);
        if(pruned+closed!=worlds || winners.empty())throw std::logic_error("incomplete domain proof");
        std::ostringstream j;j.precision(15);j<<"{\"best_cost2\":"<<best<<",\"seed_cost2\":"<<upper0
          <<",\"initial_domains\":"<<array(d)<<",\"optimal_boxes\":[";
        U count=0;for(const auto& b:winners){if(count)j<<",";j<<array(b);count+=size(b);}
        j<<"],\"optimal_count\":"<<count<<",\"worlds\":"<<worlds<<",\"counters\":{\"nodes\":"<<nodes
         <<",\"exact_scenes\":"<<memo.size()<<",\"pruned_branches\":"<<prunes<<",\"pruned_worlds\":"<<pruned
         <<",\"terminal_worlds\":"<<closed<<",\"terminal_boxes\":"<<term<<",\"uniform_boxes\":"<<uniform
         <<",\"bounds\":"<<bounds<<",\"groups\":"<<f.groups.size()<<"},\"seconds\":{\"factor_preparation\":"<<prep
         <<",\"first_witness\":"<<first_t<<",\"first_optimum\":"<<optimal_t<<",\"certified\":"<<cert<<"}";
        if(logged){auto s=trace.str();if(!s.empty())s.pop_back();j<<",\"trace\":["<<s<<"]";}
        return j.str()+"}";
    }
};
}
extern "C" const char* dw_solve(int n,int pixels,const uint8_t* z,const uint8_t* rgb,const int32_t* ofs,
    const uint8_t* bg,const uint8_t* obs,const uint8_t* weight,const uint16_t* domains,uint64_t outside,int trace){
    static thread_local std::string result;
    try {
        if(n<1 || n>16 || pixels<1 || pixels>65536)throw std::invalid_argument("unsupported problem size");
        doorway::Box d(domains,domains+n);doorway::size(d);
        auto t=Clock::now();doorway::Factors f(n,pixels,z,rgb,ofs,bg,obs,weight,outside);
        doorway::SearchN search(f,trace!=0);result=search.run(d,sec(t));
    }catch(const std::exception& e){result=std::string("{\"error\":\"")+e.what()+"\"}";}
    return result.c_str();
}
