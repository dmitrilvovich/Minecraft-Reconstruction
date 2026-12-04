#pragma once
#include "mcr/house/search.hpp"

namespace mcr::house {

using Rgb8 = std::array<std::uint8_t,3>;
struct ImageWindow {
    std::uint32_t width, height, x, y, crop_width, crop_height;
    // Checks dimensions and the score/index ranges; RGB frames are row-major.
    std::size_t pixel_count() const;
};
struct ProjectedSample {
    std::uint32_t pixel; // row-major inside the crop
    double near_depth, far_depth;    // envelope of the full cell along this ray
    std::array<double,3> depth; // full cube, bottom slab, top slab; nonfinite = missed
    std::array<Rgb8,variants> rgb; // frozen variant ledger order, including column zero
};
struct ProjectedCell {
    std::vector<std::uint8_t> eligible; // one byte per crop pixel; nonzero means eligible
    std::vector<ProjectedSample> samples;
};
struct ImageFactors {
    int cells;
    Score constant{};
    std::vector<Group> groups;
    std::vector<std::uint8_t> crop_eligible; // exact intersection (0 or 1); outside follows the optional viewport selection
    std::size_t active_pixels{};
    Problem problem() const { return Problem(cells,constant,groups); }
};

// No file access, renderer, search domains, true scene or paired observation.
ImageFactors compile_image(ImageWindow window, std::span<const ProjectedCell> cells,
                           std::span<const Rgb8> background, std::span<const Rgb8> target,
                           std::span<const std::uint8_t> selection={}); // empty = whole viewport

} // namespace mcr::house
