#include "format.hpp"
#define PICOJSON_USE_INT64
#include "picojson.h"
#include <ostream>

namespace {
using namespace mcr::house;
using V=picojson::value;using A=picojson::array;using O=picojson::object;
template<typename T> V number(T x) {return V(static_cast<std::int64_t>(x));}
V ints(const Box& b) {
    A a; a.reserve(b.size()); for (int x:b) a.push_back(number(x)); return V(std::move(a));
}
V boxes(const std::vector<Box>& list) {
    A a; a.reserve(list.size()); for (auto& b:list) a.push_back(ints(b)); return V(std::move(a));
}
V result_json(const Result& r) {
    return V(O{
        {"status",V(r.certified?"CERTIFIED":"UNRESOLVED")},{"seed_state",ints(r.seed)},
        {"initial_domains",ints(r.initial_domains)},{"initial_worlds",V(r.initial_worlds)},
        {"initial_feasible_cost",number(r.initial_feasible_cost)},{"root_lower",number(r.root_lower)},
        {"root_search_upper",number(r.root_search_upper)},{"best_cost",number(r.best_cost)},{"global_lower",number(r.global_lower)},
        {"witness",ints(r.witness)},{"variants",ints(r.variant)},{"complete_optimum_set",V(r.certified)},
        {"boxes",boxes(r.boxes)},{"supported_masks",r.supported_masks?ints(*r.supported_masks):V()},
        {"optimal_scene_count",r.optimal_scene_count?V(*r.optimal_scene_count):V()},
        {"open_boxes",number(r.frontier.size())},{"frontier",boxes(r.frontier)},{"nodes",number(r.trace.size())},
        {"bound_calls",number(r.bound_calls)},{"strictly_removed_values",number(r.removed_values)},
        {"pruned_nodes",number(r.pruned_nodes)},{"uniform_leaves",number(r.uniform_leaves)},{"exact_evaluations",number(r.exact_evaluations)},
        {"seed_seconds",V(r.seed_seconds)},{"first_best_seconds",V(r.first_best_seconds)},
        {"certified_seconds",r.certified_seconds?V(*r.certified_seconds):V()},{"search_seconds",V(r.search_seconds)},
        {"budget_nodes",number(r.budget.nodes)},{"budget_seconds",V(r.budget.seconds)}});
}
V node_json(const Node& n) {
    O o; A steps;
    for (const auto& s : n.steps) {
        A edits; for (auto [c,m]:s.edits) edits.emplace_back(A{number(c),number(m)});
        steps.emplace_back(A{number(s.cutoff),V(std::move(edits))});
    }
    o["steps"]=V(std::move(steps));
    switch (n.end) {
    case NodeEnd::empty: o["end"]=V("empty"); break;
    case NodeEnd::uniform: o["end"]=V("uniform"); o["value"]=number(n.value); break;
    case NodeEnd::prune: o["end"]=V("prune"); o["lo"]=number(n.value); o["cutoff"]=number(n.cutoff); break;
    case NodeEnd::split: o["end"]=V("split"); o["cell"]=number(n.cell); o["order"]=ints(n.order); break;
    }
    return V(std::move(o));
}
}
namespace mcr::house::format {
std::string result_text(const Result& r){return result_json(r).serialize();}
std::string trace_text(const Result& r){
    A a;for(const auto& n:r.trace)a.push_back(node_json(n));return V(std::move(a)).serialize();
}
void write_factors(std::ostream& out,const ImageFactors& f) {
    out<<"MCRF1 "<<f.cells<<' '<<f.groups.size()<<' '<<f.constant<<'\n';
    for (const auto& g:f.groups) {
        out<<g.background<<' '<<g.front_to_back.size()<<'\n';
        for (const auto& e:g.front_to_back) {
            out<<e.cell<<' '<<e.hit_mask;
            for (auto v:e.cost) out<<' '<<v;
            out<<'\n';
        }
    }
}
} // namespace mcr::house::format
