#include "image_input.hpp"

#define PICOJSON_USE_INT64
#include "picojson.h"
#include <charconv>
#include <climits>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <locale>
#include <stdexcept>
#include <string_view>

namespace {
using namespace mcr::house;
using V=picojson::value;
using A=picojson::array;
using O=picojson::object;

template<typename T> T token(std::istream& in) {
    T x{};
    if (!(in>>x)) throw std::runtime_error("invalid or truncated input");
    return x;
}
std::ifstream input(const std::filesystem::path& path) {
    std::ifstream in(path);
    if (!in) throw std::runtime_error("cannot read "+path.string());
    in.imbue(std::locale::classic()); return in;
}
void end_of_input(std::istream& in) {
    std::string extra;
    if (in>>extra || !in.eof()) throw std::runtime_error("trailing input");
}
Problem read_problem(const std::filesystem::path& path) {
    auto in=input(path);
    if (token<std::string>(in)!="MCRF1") throw std::runtime_error("expected MCRF1 factors");
    const int n=token<int>(in), g=token<int>(in);
    const Score constant=token<Score>(in);
    if (n<1 || n>INT_MAX/states || g<0 || g>=INT_MAX) throw std::runtime_error("invalid factor dimensions");
    std::vector<Group> groups;
    for (int j=0;j<g;++j) {
        Group group{token<Score>(in),{}};
        const int k=token<int>(in);
        if (k<0 || k>n) throw std::runtime_error("invalid group size");
        for (int e=0;e<k;++e) {
            Edge edge{token<int>(in),token<int>(in),{}};
            for (auto& cost : edge.cost) cost=token<Score>(in);
            group.front_to_back.push_back(edge);
        }
        groups.push_back(std::move(group));
    }
    end_of_input(in); return Problem(n,constant,groups);
}
Box read_domains(const char* arg,int n) {
    if (std::string_view(arg)=="-") return Box(n,all_states);
    auto in=input(arg); Box d;
    for (int i=0;i<n;++i) d.push_back(token<int>(in));
    end_of_input(in); return d;
}
template<typename T> T argument(std::string_view s) {
    T x{}; auto [end,ec]=std::from_chars(s.data(),s.data()+s.size(),x);
    if (ec!=std::errc{} || end!=s.data()+s.size()) throw std::invalid_argument("invalid numeric budget");
    return x;
}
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
} // namespace
int main(int argc,char** argv) {
    const auto mode=argc>1?std::string_view(argv[1]):std::string_view{};
    const bool dump=mode=="--dump-factors",image=mode=="--image";
    const int shift=image?3:0;
    if (dump ? argc!=7 : (argc!=5+shift && argc!=7+shift)) {
        std::cerr<<"Usage: mcr_house_search FACTORS DOMAINS|- NEW_RESULT NEW_TRACE [MAX_NODES SECONDS]\n"
                   "       mcr_house_search --image LAYERS BG.rgb TARGET.rgb DOMAINS|- NEW_RESULT NEW_TRACE [MAX_NODES SECONDS]\n"
                   "       mcr_house_search --dump-factors LAYERS BG.rgb TARGET.rgb NEW_FACTORS NEW_CROP_MASK\n";
        return 2;
    }
    try {
        namespace fs=std::filesystem;
        const char* first_out=argv[dump?5:3+shift];const char* second_out=argv[dump?6:4+shift];
        if (fs::exists(first_out) || fs::exists(second_out) ||
            fs::weakly_canonical(fs::absolute(first_out))==fs::weakly_canonical(fs::absolute(second_out)))
            throw std::runtime_error("choose two separate, new output files");
        if (dump) {
            auto factors=cli::compile_files(argv[2],argv[3],argv[4]);
            cli::dump_factors(factors,first_out,second_out);
            std::cout<<"groups="<<factors.groups.size()<<" active_pixels="<<factors.active_pixels<<" constant="<<factors.constant<<'\n';
            return 0;
        }
        // The image path constructs the Problem in memory. It never reads or writes an MCRF1 file.
        auto f=image?cli::compile_files(argv[2],argv[3],argv[4]).problem():read_problem(argv[1]);
        auto d=read_domains(argv[2+shift],f.cells());
        Budget budget;
        if (argc==7+shift) {
            budget.nodes=argument<std::uint64_t>(argv[5+shift]); budget.seconds=argument<double>(argv[6+shift]);
            if (budget.nodes>std::uint64_t(INT64_MAX)) throw std::invalid_argument("node budget outside the JSON integer range");
        }
        auto r=search(f,d,budget);
        std::ofstream trace(second_out); trace.exceptions(std::ios::badbit|std::ios::failbit); trace<<'[';
        for (std::size_t i=0;i<r.trace.size();++i) trace<<(i?",":"")<<node_json(r.trace[i]).serialize();
        trace<<"]\n"; trace.close();
        std::ofstream out(first_out); out.exceptions(std::ios::badbit|std::ios::failbit); out<<result_json(r).serialize()<<'\n'; out.close();
        std::cout<<(r.certified?"CERTIFIED":"UNRESOLVED")<<" upper="<<r.best_cost<<" lower="<<r.global_lower<<" nodes="<<r.trace.size()<<'\n';
    } catch (const std::exception& e) { std::cerr<<"house search: "<<e.what()<<'\n'; return 1; }
}
