#include "mcr/house/image_factors.hpp"
#include <algorithm>
#include <cmath>
#include <limits>
#include <map>
#include <stdexcept>
#include <tuple>

namespace mcr::house {
namespace {
constexpr auto shape_masks = [] {
    std::array<int,3> m{};
    for (int s=1;s<states;++s) m[(s-1)%3]|=1<<s;
    return m;
}();

Score loss(const Rgb8& a,const Rgb8& b) {
    Score total=0;
    for (std::size_t k=0;k<3;++k) {
        int d=std::abs(int(a[k])-int(b[k]));
        total+=d<=8 ? d*d : 16*d-64;
    }
    return total;
}
struct Candidate { int cell,hit; const ProjectedSample* sample; };
using Owners=std::vector<std::pair<int,int>>;
} // namespace

std::size_t ImageWindow::pixel_count() const {
    const auto area=std::uint64_t(width)*height;
    if (!width || !height || x>width || y>height || !crop_width || !crop_height ||
        crop_width>width-x || crop_height>height-y)
        throw std::invalid_argument("invalid image window");
    // Every group maximum and constant are bounded by 12048 times its pixel count.
    constexpr auto score_limit=((std::uint64_t{1}<<55)-1)/12048;
    if (area>std::numeric_limits<std::size_t>::max() || area>score_limit ||
        std::uint64_t(crop_width)*crop_height>std::numeric_limits<std::uint32_t>::max())
        throw std::invalid_argument("image exceeds pixel index or exact score range");
    return static_cast<std::size_t>(area);
}

ImageFactors compile_image(ImageWindow w,std::span<const ProjectedCell> cells,
                           std::span<const Rgb8> background,std::span<const Rgb8> target,
                           std::span<const std::uint8_t> selection) {
    const auto area=w.pixel_count(), crop=std::size_t(w.crop_width)*w.crop_height;
    if ((!selection.empty() && selection.size()!=area) || background.size()!=area || target.size()!=area || cells.empty() ||
        cells.size()>std::size_t(std::numeric_limits<int>::max()/states))
        throw std::invalid_argument("incompatible image or cell dimensions");

    ImageFactors out{};
    out.cells=static_cast<int>(cells.size());
    out.crop_eligible.assign(crop,1);
    if (!selection.empty()) for (std::size_t p=0;p<crop;++p)
        out.crop_eligible[p]=selection[(w.y+p/w.crop_width)*w.width+w.x+p%w.crop_width]!=0;
    for (const auto& cell:cells) {
        if (cell.eligible.size()!=crop) throw std::invalid_argument("cell mask dimensions");
        for (std::size_t p=0;p<crop;++p) out.crop_eligible[p]&=(cell.eligible[p]!=0);
    }
    std::vector<std::vector<Candidate>> rays(crop);
    for (int c=0;c<out.cells;++c) {
        for (const auto& s:cells[c].samples) {
            if (s.pixel>=crop) throw std::invalid_argument("sample outside crop");
            if (!out.crop_eligible[s.pixel]) continue;
            int hit=0;
            for (std::size_t k=0;k<s.depth.size();++k)
                if (std::isfinite(s.depth[k])) hit|=shape_masks[k];
            auto& ray=rays[s.pixel];
            if (!hit || !std::isfinite(s.near_depth) || !std::isfinite(s.far_depth) || s.far_depth<s.near_depth ||
                (!ray.empty() && ray.back().cell==c))
                throw std::invalid_argument("invalid or duplicate projected owner");
            ray.push_back({c,hit,&s});
        }
    }

    // On selected ownerless rays the measured background cost is constant.
    // The enclosed house profile also selects the background outside its working crop.
    std::map<Owners,Group> buckets; // lexicographic Python tuple order, including shorter prefixes first
    Owners key;
    for (std::size_t y=0;y<w.height;++y) for (std::size_t x=0;x<w.width;++x) {
        const auto i=y*w.width+x;
        if (!selection.empty() && !selection[i]) continue;
        if (x<w.x || x>=w.x+w.crop_width || y<w.y || y>=w.y+w.crop_height) {
            out.constant+=loss(background[i],target[i]); continue;
        }
        const auto p=(y-w.y)*w.crop_width+(x-w.x);
        if (!out.crop_eligible[p]) continue;
        auto& ray=rays[p];
        if (ray.empty()) {out.constant+=loss(background[i],target[i]); continue;}
        ++out.active_pixels;
        std::sort(ray.begin(),ray.end(),[](const Candidate& a,const Candidate& b){
            return std::tie(a.sample->near_depth,a.sample->far_depth,a.cell)<std::tie(b.sample->near_depth,b.sample->far_depth,b.cell);
        });
        key.clear();
        for (std::size_t j=0;j<ray.size();++j) {
            const auto& owner=ray[j];const auto& s=*owner.sample;
            if (j && !(ray[j-1].sample->far_depth<=s.near_depth+1e-9 && ray[j-1].sample->near_depth<s.near_depth))
                throw std::invalid_argument("ambiguous or overlapping owner order");
            key.emplace_back(owner.cell,owner.hit);
        }
        auto [it,created]=buckets.try_emplace(key,Group{});
        auto& group=it->second;
        if (created) {
            group.front_to_back.reserve(key.size());
            for (auto [cell,hit]:key) group.front_to_back.push_back({cell,hit,{}});
        }
        group.background+=loss(background[i],target[i]);
        for (std::size_t j=0;j<ray.size();++j) {
            auto& edge=group.front_to_back[j];const auto& rgb=ray[j].sample->rgb;
            for (std::size_t v=0;v<rgb.size();++v) edge.cost[v]+=loss(rgb[v],target[i]);
        }
    }
    out.groups.reserve(buckets.size());
    for (auto& entry:buckets) out.groups.push_back(std::move(entry.second));
    return out;
}
} // namespace mcr::house
