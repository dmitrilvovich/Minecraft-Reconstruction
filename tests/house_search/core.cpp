#include "mcr/house/search.hpp"

#include <algorithm>
#include <iostream>
#include <limits>
#include <stdexcept>

using namespace mcr::house;

namespace {
void require(bool ok,const char* what) { if (!ok) throw std::runtime_error(what); }
template<class F> void rejects(F f) {
    try { f(); } catch (const std::invalid_argument&) { return; }
    throw std::runtime_error("invalid input accepted");
}
struct World { Box s, variant; Score cost; };
bool contains(const Box& b,const Box& s) {
    for (std::size_t i=0;i<b.size();++i) if (!(b[i]&(1<<s[i]))) return false;
    return true;
}
// Independent literal first-hit scorer. Enumerate complete per-cell variant choices;
// do not call the production kernel to evaluate an assignment or bound.
World literal(const std::vector<Group>& groups,Score constant,const Box& s) {
    World best{s,{},std::numeric_limits<Score>::max()}; Box vs(s.size());
    auto visit=[&](auto&& self,std::size_t c)->void {
        if (c<s.size()) {
            for (int v=0;v<(s[c]==7?4:1);++v) { vs[c]=v; self(self,c+1); }
            return;
        }
        Score sum=constant;
        for (const auto& g:groups) {
            Score chosen=g.background;
            for (const auto& e:g.front_to_back) {
                int state=s[e.cell];
                if (e.hit_mask&(1<<state)) { chosen=e.cost[state+(state>7?3:0)+vs[e.cell]]; break; }
            }
            sum+=chosen;
        }
        if (sum<best.cost) { best.cost=sum; best.variant=vs; }
    };
    visit(visit,0); return best;
}
void table(const Problem& p,const std::vector<Group>& groups,Score constant,const Box& domains) {
    const int n=p.cells(); std::vector<World> worlds; Box s(n);
    auto enumerate=[&](auto&& self,int i)->void {
        if (i==n) { auto expected=literal(groups,constant,s); auto actual=p.exact(s);
            require(actual.first==expected.cost && actual.second==expected.variant,"coherent exact score/variants");
            worlds.push_back(std::move(expected)); return; }
        for (int j=0;j<states;++j) if (domains[i]&(1<<j)) {s[i]=j; self(self,i+1);}
    };
    enumerate(enumerate,0);
    auto check_bounds=[&](const Box& box) {
        auto b=p.bounds(box);
        for (const auto& w:worlds) if (contains(box,w.s)) {
            require(b.lower<=w.cost && w.cost<=b.upper,"whole-box bound");
            for (int c=0;c<n;++c) require(b.conditional[c*states+w.s[c]]<=w.cost,"conditional bound");
        }
    };
    check_bounds(domains);
    for (int c=0;c<n;++c) for (int v=0;v<states;++v) if (domains[c]&(1<<v)) {
        auto b=domains;b[c]=1<<v;check_bounds(b);
    }
    auto r=search(p,domains); require(r.certified && r.frontier.empty(),"unrestricted solve incomplete");
    const Score opt=std::min_element(worlds.begin(),worlds.end(),[](const World& a,const World& b){return a.cost<b.cost;})->cost;
    std::uint64_t winners=0; Box support(n);
    for (const auto& w:worlds) {
        int covering=0;
        for (const auto& b:r.boxes) if (contains(b,w.s)) ++covering;
        require(covering==(w.cost==opt),"incomplete or overlapping joint set");
        if (covering) {++winners; for(int c=0;c<n;++c) support[c]|=1<<w.s[c];}
    }
    require(r.best_cost==opt && r.global_lower==opt && r.optimal_scene_count==std::to_string(winners) &&
            r.supported_masks==support && r.initial_worlds==std::to_string(worlds.size()),"marginals/counts");
    std::vector<Box> pending{domains};
    for (const auto& node:r.trace) {
        require(!pending.empty(),"extra node"); auto b=pending.back();pending.pop_back();
        for (const auto& step:node.steps) {
            auto next=b;
            for (auto [c,m]:step.edits) {require((m&~b[c])==0,"new state introduced");next[c]=m;}
            for (const auto& w:worlds) if(contains(b,w.s) && !contains(next,w.s)) require(w.cost>step.cutoff,"unsafe deletion");
            b=next;
        }
        if (node.end==NodeEnd::split) {
            auto sorted=node.order;std::sort(sorted.begin(),sorted.end());Box allowed;
            for(int v=0;v<states;++v) if(b[node.cell]&(1<<v)) allowed.push_back(v);
            require(sorted==allowed,"split coverage");
            for(auto it=node.order.rbegin();it!=node.order.rend();++it) {b[node.cell]=1<<*it;pending.push_back(b);}
        } else for(const auto& w:worlds) if(contains(b,w.s)) {
            if(node.end==NodeEnd::prune) require(w.cost>=node.value && node.value>node.cutoff && node.cutoff>=opt,"unsafe strict prune");
            else require(node.end==NodeEnd::uniform && w.cost==node.value,"nonuniform leaf or false empty");
        }
    }
    require(pending.empty(),"incomplete proof");
}
Edge flat(int c,int hit,Score val) {Edge e{c,hit,{}};e.cost.fill(val);return e;}
void run() {
    // A photograph can support two correlated worlds, while the product of its
    // marginals would incorrectly include both air and both occupied.
    auto e0=flat(0,2,0),e1=flat(1,2,0);
    std::vector<Group> either{{4,{e0,e1}},{0,{flat(0,2,1)}},{0,{flat(1,2,1)}}};
    Problem pair(2,0,either);table(pair,either,0,{3,3});
    auto twins=search(pair,{3,3});require(twins.boxes.size()==2 && twins.optimal_scene_count=="2","lost equal global optima");
    auto partial=search(pair,{3,3},{1,90});
    require(!partial.certified && partial.frontier.size()==2 && !partial.supported_masks && !partial.optimal_scene_count &&
        partial.trace[0].end==NodeEnd::split,"split frontier claimed complete");
    for (int a=0;a<2;++a) for(int b=0;b<2;++b)
        require(contains(partial.frontier[0],{a,b})!=contains(partial.frontier[1],{a,b}),"unresolved partition");
    auto no_nodes=search(pair,{3,3},{0,90}),no_time=search(pair,{3,3},{100,0});
    for (const auto* q:{&no_nodes,&no_time})
        require(!q->certified && !q->certified_seconds && q->frontier==std::vector<Box>{{3,3}} && !q->supported_masks &&
                !q->optimal_scene_count && q->trace.empty() && q->global_lower<=twins.best_cost && twins.best_cost<=q->best_cost,"zero budget");
    // Two mutually exclusive optimal boxes, each with 150 completely hidden cells.
    Box free(152,all_states);free[0]=free[1]=3;
    auto huge=search(Problem(152,0,either),free);
    require(huge.certified && huge.optimal_scene_count=="246906681061630902941991239744492319083495005872878240547964419589004940179842946604508115543809698888407415786532288057568481806006747766451301697680567790910897280498" &&
            *huge.supported_masks==free,"exact count beyond 64 bits");
    // Competing stone texture variants. Per-group independent choices would score zero.
    Edge v=flat(0,1<<7,30),w=v;v.cost[7]=0;w.cost[8]=0;
    Problem conflicting(1,0,std::vector<Group>{{90,{v}},{90,{w}}});
    require(conflicting.exact(Box{7})==std::pair<Score,Box>{30,{0}},"incoherent/unordered variant");
    for (int n:{3,5}) {
        std::vector<Group> groups{{15,{}}};
        for(int j=0;j<9;++j) {
            Group g{(j*17+11)%62,{}};
            for(int i=0;i<n;++i) {
                int c=(i+j)%n,mask=0;
                for(int state=1;state<13;++state) if((state-1)%3!=(j+i)%4) mask|=1<<state;
                auto e=flat(c,mask,0);for(int k=0;k<variants;++k) e.cost[k]=(j*31+i*13+k*(i+4)+k*k)%71;
                g.front_to_back.push_back(e);
            }
            groups.push_back(g);
        }
        table(Problem(n,7,groups),groups,7,Box(n,n==3?all_states:((1<<0)|(1<<7)|(1<<12))));
    }
    rejects([&]{(void)search(pair,{0,1});});rejects([&]{(void)search(pair,{1,1},{4,-1});});
    rejects([&]{(void)pair.exact(Box{1,13});});
    rejects([&]{(void)Problem(2,0,std::vector<Group>{{1,{e0,e0}}});});
    rejects([&]{(void)Problem(2,0,std::vector<Group>{{1,{flat(2,2,1)}}});});
    rejects([&]{(void)Problem(2,0,std::vector<Group>{{1,{flat(0,2,-1)}}});});
    rejects([&]{(void)Problem(2,std::numeric_limits<Score>::max(),{});});
}
}
int main() {
    try { run(); std::cout<<"Passed: 2197 all-state and 243 five-owner explicit worlds, ties, coherent variants, bounds, frontier and exact counts.\n"; }
    catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}
}
