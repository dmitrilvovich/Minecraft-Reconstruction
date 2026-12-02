#include "mcr/house/search.hpp"

#include <algorithm>
#include <bit>
#include <chrono>
#include <cmath>
#include <stdexcept>

namespace mcr::house {
namespace {
int size_of(int m) { return std::popcount(static_cast<unsigned>(m)); }
int first(int m) { return std::countr_zero(static_cast<unsigned>(m)); }
Box first_scene(const Box& box) {
    Box s; s.reserve(box.size());
    for (int m : box) s.push_back(first(m));
    return s;
}
// World counts need only products by 1..13 and sums of disjoint boxes.
struct Count {
    static constexpr std::uint32_t radix = 1000000000;
    std::vector<std::uint32_t> digits{0}; // little endian, base 10^9
    static Count volume(const Box& box) {
        Count out; out.digits[0]=1;
        for (int m : box) {
            std::uint64_t carry=0;
            for (auto& d : out.digits) {
                const auto v=std::uint64_t(d)*size_of(m)+carry;
                d=static_cast<std::uint32_t>(v%radix); carry=v/radix;
            }
            if (carry) out.digits.push_back(static_cast<std::uint32_t>(carry));
        }
        return out;
    }
    void add(const Count& other) {
        digits.resize(std::max(digits.size(),other.digits.size()));
        std::uint32_t carry=0;
        for (std::size_t i=0;i<digits.size();++i) {
            auto v=digits[i]+(i<other.digits.size()?other.digits[i]:0)+carry;
            digits[i]=v%radix; carry=v/radix;
        }
        if (carry) digits.push_back(carry);
    }
    std::string str() const {
        std::string s=std::to_string(digits.back());
        for (std::size_t i=digits.size()-1;i>0;--i) {
            auto chunk=std::to_string(digits[i-1]); s.append(9-chunk.size(),'0'); s+=chunk;
        }
        return s;
    }
};
Box argmin(const Bounds& b, const Box& box) {
    Box s(box.size());
    for (std::size_t c=0;c<s.size();++c) {
        int v=first(box[c]);
        for (int k=v+1;k<states;++k)
            if ((box[c]&(1<<k)) && b.conditional[c*states+k]<b.conditional[c*states+v]) v=k;
        s[c]=v;
    }
    return s;
}
Box tighten(const Box& box, const Bounds& b, Score cap) {
    Box next=box;
    for (std::size_t c=0;c<box.size();++c)
        for (int s=0;s<states;++s)
            if (b.conditional[c*states+s]>cap) next[c]&=~(1<<s);
    return next;
}
bool empty(const Box& b) { return std::find(b.begin(),b.end(),0)!=b.end(); }
} // namespace

Result search(const Problem& f, const Box& ds, Budget budget) {
    using Clock=std::chrono::steady_clock;
    const auto start=Clock::now();
    auto elapsed=[&]{return std::chrono::duration<double>(Clock::now()-start).count();};
    if (ds.size()!=std::size_t(f.cells()) || std::any_of(ds.begin(),ds.end(),[](int m){return m<=0||m>all_states;}) ||
        !std::isfinite(budget.seconds) || budget.seconds<0) throw std::invalid_argument("invalid search domains/budget");
    Result r; r.budget=budget; r.initial_domains=ds;
    r.seed=first_scene(ds); r.witness=r.seed;
    auto seed=f.exact(r.seed); r.best_cost=r.initial_feasible_cost=seed.first; r.variant=std::move(seed.second);
    r.exact_evaluations=1; r.seed_seconds=r.first_best_seconds=elapsed();
    auto score=[&](const Box& s) {
        auto [v,vs]=f.exact(s); ++r.exact_evaluations;
        if (v<r.best_cost) {
            r.best_cost=v; r.witness=s; r.variant=std::move(vs); r.first_best_seconds=elapsed();
        }
        return v;
    };
    auto bound=[&](const Box& b){ ++r.bound_calls; return f.bounds(b); };
    r.root_lower=bound(ds).lower;
    // Try a root-bound witness. Speculative filters here change no proof domain.
    Box trial=ds;
    for (int i=0;i<=f.cells();++i) {
        auto b=bound(trial); score(argmin(b,trial)); auto next=tighten(trial,b,r.root_lower);
        if (empty(next) || next==trial || r.best_cost==r.root_lower || elapsed()>=budget.seconds) break;
        trial=std::move(next);
    }
    if (r.best_cost>r.root_lower) {
        Box s=r.witness;
        for (int pass=0;pass<3;++pass) {
            const Score old=r.best_cost;
            for (std::size_t c=0;c<ds.size() && elapsed()<budget.seconds;++c) {
                const int before=s[c];
                for (int v=0;v<states;++v) if ((ds[c]&(1<<v)) && v!=before) { s[c]=v; score(s); }
                s[c]=r.witness[c];
            }
            if (old==r.best_cost || elapsed()>=budget.seconds) break;
        }
    }
    r.root_search_upper=r.best_cost;
    std::vector<Box> stack{ds};
    std::vector<std::pair<Score,Box>> uniform;
    while (!stack.empty() && r.trace.size()<budget.nodes && elapsed()<budget.seconds) {
        Box box=std::move(stack.back()); stack.pop_back();
        auto& node=r.trace.emplace_back();
        for (;;) {
            auto b=bound(box);
            if (b.lower>r.best_cost) {
                node.end=NodeEnd::prune; node.value=b.lower; node.cutoff=r.best_cost; ++r.pruned_nodes; break;
            }
            if (b.upper==b.lower) {
                if (score(first_scene(box))!=b.lower) throw std::logic_error("uniform leaf disagrees with witness");
                node.end=NodeEnd::uniform; node.value=b.lower; uniform.emplace_back(b.lower,std::move(box)); break;
            }
            auto next=tighten(box,b,r.best_cost);
            if (next!=box) {
                auto& step=node.steps.emplace_back(Reduction{r.best_cost,{}});
                for (int c=0;c<f.cells();++c) if (box[c]!=next[c]) {
                    step.edits.emplace_back(c,next[c]); r.removed_values+=size_of(box[c])-size_of(next[c]);
                }
                if (empty(next)) { node.end=NodeEnd::empty; ++r.pruned_nodes; break; }
                box=std::move(next); continue;
            }
            auto old=r.best_cost; score(argmin(b,box));
            if (r.best_cost<old) continue;
            int c=-1;
            for (int i=0;i<f.cells();++i) if (size_of(box[i])>1 && (c<0 || b.impact[i]>b.impact[c])) c=i;
            if (c<0) throw std::logic_error("nonuniform singleton");
            node.end=NodeEnd::split; node.cell=c;
            for (int s=0;s<states;++s) if (box[c]&(1<<s)) node.order.push_back(s);
            // Stable order: lowest conditional cost, then lowest state. DFS pops the back.
            std::stable_sort(node.order.begin(),node.order.end(),[&](int a,int z){return b.conditional[c*states+a]<b.conditional[c*states+z];});
            for (auto it=node.order.rbegin();it!=node.order.rend();++it) { box[c]=1<<*it; stack.push_back(box); }
            break;
        }
    }
    r.certified=stack.empty(); if (r.certified) r.certified_seconds=elapsed();
    r.frontier=std::move(stack); r.uniform_leaves=uniform.size();
    r.global_lower=r.certified?r.best_cost:r.root_lower;
    r.initial_worlds=Count::volume(ds).str();
    for (auto& [v,b] : uniform) if (v==r.best_cost) r.boxes.push_back(std::move(b));
    if (r.certified) {
        if (r.boxes.empty()) throw std::logic_error("certificate covers no optimum");
        Count count; Box supported(ds.size());
        for (const auto& b : r.boxes) {
            count.add(Count::volume(b));
            for (std::size_t c=0;c<b.size();++c) supported[c]|=b[c];
        }
        r.optimal_scene_count=count.str(); r.supported_masks=std::move(supported);
    }
    r.search_seconds=elapsed(); return r;
}
} // namespace mcr::house
