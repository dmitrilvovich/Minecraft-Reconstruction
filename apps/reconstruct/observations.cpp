// Separate application entry point. The exact PNG interface and inference core
// are unchanged. An omitted ray contributes no constraint, including background.
#include "input.hpp"
#include <array>
#include <iostream>
#include <map>
#include <stdexcept>

namespace {
using namespace mcr;
using namespace mcr::app;
Json str(const char* s) { return Json(std::string(s)); }
Json num(std::size_t n) { return Json(static_cast<double>(n)); }
constexpr std::array names{"air", "bottom_slab", "top_slab"};
Json solve(const Input& input, const std::vector<Observation>& observations) {
    std::vector<A2Constraint> factors;
    std::vector<Ray> rays;
    std::array<bool,8> touched{};
    std::array<std::size_t,3> counts{};
    for (const auto& o : observations) {
        rays.push_back(pixel_ray(input,o.column,o.row));
        const A2TraversalRay traversal(input.grid,rays.back(),input.palette);
        for (const auto& step : traversal.steps())
            if (step.bottom_hit || step.top_hit) touched.at(step.cell) = true;
        factors.emplace_back(std::vector<A2RayCell>(traversal.steps().begin(),traversal.steps().end()),o.label,input.palette);
        ++counts.at(code(o.label));
    }
    const A2Problem problem(input.grid.size(),std::move(factors),input.palette);
    const A2Domains domains(input.grid.size());
    InferenceStats stats;
    const auto result = exact_supports(problem,domains,stats,nullptr,{true,true,nullptr});
    Json witness;
    if (result.feasible) {
        if (result.witnesses.empty()) throw std::runtime_error("missing SAT witness");
        const auto& world = result.witnesses.front();
        if (!contains(domains,world) || !problem.accepts(world)) throw std::runtime_error("invalid witness");
        for (std::size_t i=0; i<rays.size(); ++i)
            if (A2AabbReferenceRay(input.grid,rays[i],input.palette).sample(world) != observations[i].label)
                throw std::runtime_error("independent AABB witness check failed");
        Array states;
        for (const auto s : world) states.push_back(str(names.at(code(s))));
        witness = Json(Object{{"states",Json(states)},{"validated_against_admitted_constraints",Json(true)}});
    }
    Array cells, unobserved;
    bool unique = result.feasible;
    for (CellId v=0; v<input.grid.size(); ++v) {
        Array supported;
        for (const auto s : a2_states) if (result.supported.at(v).contains(s)) supported.push_back(str(names.at(code(s))));
        unique = unique && supported.size()==1;
        const auto p = input.grid.position(v);
        cells.emplace_back(Object{{"id",num(v)}, {"position",Json(Array{num(static_cast<std::size_t>(p[0])),num(static_cast<std::size_t>(p[1])),num(static_cast<std::size_t>(p[2]))})},
            {"supported_states",Json(supported)},{"unique_state",supported.size()==1 ? supported.front() : Json()},
            {"ambiguous",Json(supported.size()>1)},{"no_admitted_ray_intersection",Json(!touched.at(v))}});
        if (!touched.at(v)) unobserved.push_back(num(v));
    }
    return Json(Object{{"schema",str("mcr-partial-reconstruction-v1")},
        {"feasibility",str(result.feasible ? "SAT" : "UNSAT")},{"projection_complete",Json(true)},
        {"metadata",input.metadata},{"joint_solution_unique",result.feasible ? Json(unique) : Json()},
        {"observations",Json(Object{{"admitted",num(observations.size())},{"background",num(counts[0])},{"stone",num(counts[1])},{"oak",num(counts[2])}})},
        {"witness",witness},{"cells",Json(cells)},{"geometrically_unobserved_cells",Json(unobserved)},
        {"unobserved_semantics",str("no admitted ray intersects either legal slab in these cells; occlusion may leave additional cells ambiguous")},
        {"witness_semantics",str("one simultaneous solution to admitted labels, not recovered truth or reproduction of all raw RGB")},
        {"support_semantics",str("exact marginal supports conditional on admitted labels and camera; arbitrary combinations need not be jointly feasible")}});
}
}

int main(int argc, char** argv) {
    if (argc==2 && std::string(argv[1])=="--help") {
        std::cout << "mcr_reconstruct_observations --camera camera.json --observations admitted.json --output result.json\n"
                     "Unknown rays must be omitted. Exit 0: complete SAT/UNSAT; 2: invalid input; 3: execution/output error.\n";
        return 0;
    }
    try {
        std::map<std::string,std::filesystem::path> args;
        for (int i=1; i<argc; i+=2) {
            const std::string key(argv[i]);
            if ((key!="--camera" && key!="--observations" && key!="--output") || i+1>=argc || std::string(argv[i+1]).empty() || !args.emplace(key,argv[i+1]).second)
                throw std::invalid_argument("invalid or duplicate arguments (see --help)");
        }
        if (args.size()!=3) throw std::invalid_argument("required: --camera --observations --output");
        const auto output=std::filesystem::weakly_canonical(args.at("--output"));
        for (const auto* key : {"--camera","--observations"}) {
            const auto source=std::filesystem::weakly_canonical(args.at(key));
            if (source==output || (std::filesystem::exists(source) && std::filesystem::exists(output) && std::filesystem::equivalent(source,output)))
                throw std::invalid_argument("output must not overwrite input");
        }
        const auto input=read_metadata(args.at("--camera"));
        const auto observations=read_observations(args.at("--observations"),input);
        const auto result=solve(input,observations);
        write_result(args.at("--output"),result);
        std::cout << result.get<Object>().at("feasibility").get<std::string>() << '\n';
        return 0;
    } catch (const std::invalid_argument& e) {
        std::cerr << "mcr_reconstruct_observations: " << e.what() << '\n'; return 2;
    } catch (const std::exception& e) {
        std::cerr << "mcr_reconstruct_observations: " << e.what() << '\n'; return 3;
    }
}
