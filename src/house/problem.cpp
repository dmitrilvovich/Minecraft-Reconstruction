#include "mcr/house/search.hpp"

#include <algorithm>
#include <climits>
#include <stdexcept>

// Directly link the frozen kernel; these signatures match apps/house_scale/kernel.cpp.
extern "C" std::int64_t hs_exact(int, int, const int*, const int*, const int*, const std::int64_t*,
                                  const std::int64_t*, std::int64_t, const int*, int*);
extern "C" void hs_bounds(int, int, const int*, const int*, const int*, const std::int64_t*,
                          const std::int64_t*, std::int64_t, const int*, std::int64_t*, std::int64_t*, std::int64_t*);

namespace mcr::house {
Problem::Problem(int n, Score constant, std::span<const Group> groups) : n_(n), constant_(constant) {
    // The frozen ABI indexes flattened cell/state and edge/variant arrays with int.
    // Physical RGB8 image scores are far below this ceiling; never let an input
    // collide with its 2^57 infinity sentinel or overflow its intermediate sums.
    constexpr Score ceiling = (Score{1} << 55) - 1;
    if (n <= 0 || n > INT_MAX / states || groups.size() >= INT_MAX || constant < 0 || constant > ceiling)
        throw std::invalid_argument("invalid first-hit problem dimensions or constant");
    Score total = constant;
    std::vector<int> seen(n, -1);
    offsets_.push_back(0);
    for (const auto& group : groups) {
        if (group.background < 0 || group.front_to_back.size() > std::size_t(INT_MAX / variants) - owner_.size())
            throw std::invalid_argument("invalid first-hit group");
        Score largest = group.background;
        for (const auto& e : group.front_to_back) {
            if (e.cell < 0 || e.cell >= n || e.hit_mask <= 0 || e.hit_mask > all_states ||
                seen[e.cell] == static_cast<int>(background_.size()))
                throw std::invalid_argument("illegal or repeated owner in one ray group");
            seen[e.cell] = static_cast<int>(background_.size());
            for (Score v : e.cost) {
                if (v < 0) throw std::invalid_argument("negative RGB cost");
                largest = std::max(largest, v);
            }
            owner_.push_back(e.cell); hit_.push_back(e.hit_mask);
            cost_.insert(cost_.end(), e.cost.begin(), e.cost.end());
        }
        if (largest > ceiling - total) throw std::invalid_argument("cost exceeds safe kernel range");
        total += largest;
        background_.push_back(group.background);
        offsets_.push_back(static_cast<int>(owner_.size()));
    }
}
std::pair<Score,std::vector<int>> Problem::exact(std::span<const int> scene) const {
    if (scene.size() != std::size_t(n_) || std::any_of(scene.begin(), scene.end(), [](int v){ return v<0 || v>=states; }))
        throw std::invalid_argument("invalid complete state assignment");
    std::vector<int> chosen(n_);
    auto score = hs_exact(n_, static_cast<int>(background_.size()), offsets_.data(), owner_.data(), hit_.data(),
                          cost_.data(), background_.data(), constant_, scene.data(), chosen.data());
    return {score, std::move(chosen)};
}
Bounds Problem::bounds(std::span<const int> box) const {
    if (box.size() != std::size_t(n_) || std::any_of(box.begin(), box.end(), [](int m){return m<=0 || m>all_states;}))
        throw std::invalid_argument("invalid domain box");
    Bounds b{}; b.conditional.resize(std::size_t(n_)*states); b.impact.resize(n_);
    Score pair[2];
    hs_bounds(n_, static_cast<int>(background_.size()), offsets_.data(), owner_.data(), hit_.data(), cost_.data(),
              background_.data(), constant_, box.data(), pair, b.conditional.data(), b.impact.data());
    b.lower=pair[0]; b.upper=pair[1]; return b;
}
} // namespace mcr::house
