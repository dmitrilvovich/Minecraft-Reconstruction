#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <optional>
#include <span>
#include <string>
#include <utility>
#include <vector>

namespace mcr::house {

using Score = std::int64_t;
using Box = std::vector<int>; // one 13-bit legal-state domain per cell
inline constexpr int states = 13, variants = 16, all_states = (1 << states) - 1;

struct Edge {
    int cell, hit_mask;
    std::array<Score, variants> cost;
};
struct Group {
    Score background;
    std::vector<Edge> front_to_back;
};
struct Bounds {
    Score lower, upper; // upper bounds every complete scene in the given box
    std::vector<Score> conditional; // [cell * states + state]
    std::vector<Score> impact;
};

// Immutable, ordered first-hit factors. No camera, file or target access in search.
class Problem {
public:
    Problem(int cells, Score constant, std::span<const Group> groups);
    int cells() const { return n_; }
    std::pair<Score, std::vector<int>> exact(std::span<const int> scene) const;
    Bounds bounds(std::span<const int> box) const;
private:
    int n_;
    Score constant_;
    std::vector<int> offsets_, owner_, hit_;
    std::vector<Score> cost_, background_;
};

struct Budget { std::uint64_t nodes = 30000; double seconds = 90; };
struct Reduction {
    Score cutoff;
    std::vector<std::pair<int,int>> edits; // simultaneous (cell, new mask); against the old box
};
enum class NodeEnd { prune, uniform, empty, split };
struct Node {
    std::vector<Reduction> steps;
    NodeEnd end{};
    Score value{}, cutoff{}; // lower bound at a prune, exact value at a uniform leaf
    int cell{};
    std::vector<int> order;
};
struct Result {
    Budget budget;
    bool certified{};
    Box initial_domains;
    std::vector<int> seed, witness, variant;
    Score initial_feasible_cost{}, root_lower{}, root_search_upper{}, best_cost{}, global_lower{};
    std::vector<Box> boxes, frontier; // frontier uses stack order (back popped first)
    std::optional<Box> supported_masks;
    std::optional<std::string> optimal_scene_count;
    std::string initial_worlds;
    std::vector<Node> trace;
    std::uint64_t bound_calls{}, removed_values{}, pruned_nodes{}, uniform_leaves{}, exact_evaluations{};
    double seed_seconds{}, first_best_seconds{}, search_seconds{};
    std::optional<double> certified_seconds;
};

// All bounds, counts, witnesses and traces belong to this one initial domain.
Result search(const Problem&, const Box&, Budget = {});
} // namespace mcr::house
