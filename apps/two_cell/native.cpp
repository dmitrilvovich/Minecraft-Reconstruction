// Two opaque cells in the declared front-on camera profile. No A2 API changes.
#include "mcr/camera/pinhole.hpp"
#include "mcr/geometry/aabb.hpp"
#include <cstdint>
#include <cstdlib>

namespace {
constexpr int side = 96, pixels = side * side;
double real(mcr::Rational q) { return double(q.numerator()) / double(q.denominator()); }

// Integer numerator for twice the Huber loss on one 8-bit channel, delta=8.
constexpr int huber2(int d) { return d <= 8 ? d*d : 16*d - 64; }
}

// Populate axial depth in blocks (0 = miss) and face-local UV fractions.
// Minecraft X is reflected in the local camera basis; JSON coordinates are not.
extern "C" int mcr_tc_project(int cell, int lo16, int hi16, std::uint8_t* depth, double* uv) {
    using namespace mcr;
    if ((cell != 0 && cell != 1) || lo16 < 0 || hi16 <= lo16 || hi16 > 16) return 1;
    try {
        const int z = cell == 0 ? 0 : -2;
        const Rational lo(lo16,16), hi(hi16,16);
        const PinholeCamera cam{"south",{Rational(1,2),Rational(1,2),4},
            {0,0,-1},{-1,0,0},{0,1,0},side,side,240,240,48,48};
        const Aabb box({0,lo,z},{1,hi,z+1});
        for (int y=0; y<side; ++y) for (int x=0; x<side; ++x) {
            const int i=y*side+x;
            depth[i]=0; uv[2*i]=uv[2*i+1]=0;
            const auto ray=cam.pixel(x,side-1-y);
            const auto h=intersect(ray,box);
            if (!h) continue;
            const auto p=ray.at(h->enter);
            if (p[2] != z+1 || h->enter != 3-z) return 2; // unsupported face/depth
            depth[i]=static_cast<std::uint8_t>(h->enter.numerator()); // denominator is 1
            uv[2*i]=real(1-p[0]); uv[2*i+1]=real((hi-p[1])/(hi-lo));
        }
        return 0;
    } catch (...) { return 3; } // no C++ exception crosses the C ABI
}

// One legal state and coherent render variant per cell for every ray of a call.
// Optional output buffers permit scoring only, or rendering the same factors.
extern "C" std::uint64_t mcr_tc_evaluate(
    const std::uint8_t* d0, const std::uint8_t* rgb0,
    const std::uint8_t* d1, const std::uint8_t* rgb1,
    const std::uint8_t* plate, const std::uint8_t* obs, const std::uint8_t* weight,
    std::uint8_t* pred, std::uint8_t* owner, std::uint8_t* depth) {
    std::uint64_t sum=0;
    for (int i=0; i<pixels; ++i) {
        const int f=d0[i], r=d1[i];
        const int who=f && (!r || f<r) ? 1 : r ? 2 : 0;
        const auto* color=who==1 ? rgb0 : who==2 ? rgb1 : plate;
        if (owner) owner[i]=static_cast<std::uint8_t>(who);
        if (depth) depth[i]=static_cast<std::uint8_t>(who==1 ? f : who==2 ? r : 0);
        int loss=0;
        for (int c=0; c<3; ++c) {
            const int j=3*i+c;
            if (pred) pred[j]=color[j];
            loss+=huber2(std::abs(int(color[j])-int(obs[j])));
        }
        sum+=std::uint64_t(weight[i])*loss; // full-crop bound < 29 billion
    }
    return sum;
}
