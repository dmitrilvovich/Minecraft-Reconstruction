#include "mcr/camera/pinhole.hpp"
#include "mcr/geometry/aabb.hpp"
#include <array>
#include <cstdint>

// Same pinhole camera, south UV conventions and half-open AABB test as two_cell.
// Fail closed on any sampled non-south face. Cells 2/3 are disjoint at equal depth.
extern "C" int fc_project(int cell, int low, int high, std::uint8_t* depths, double* uv) {
    using namespace mcr;
    constexpr std::array<int,4> world_x{0,0,-1,1}, world_z{0,-4,-10,-10};
    if (cell<0 || cell>=4 || low<0 || high>16 || low>=high) return 1;
    try {
        int x=world_x[cell], z=world_z[cell];
        Rational lo(low,16), hi(high,16);
        PinholeCamera cam{"south",{Rational(1,2),Rational(1,2),4},{0,0,-1},
            {-1,0,0},{0,1,0},96,96,240,240,48,48};
        Aabb box({-x,lo,z},{1-x,hi,z+1});
        auto real=[](Rational q){return double(q.numerator())/q.denominator();};
        for (int i=0;i<96*96;++i) {
            depths[i]=0; uv[2*i]=uv[2*i+1]=0;
            auto ray=cam.pixel(i%96,95-i/96);
            auto h=intersect(ray,box);
            if (!h) continue;
            auto p=ray.at(h->enter);
            if (p[2]!=z+1 || h->enter!=3-z) return 2;
            depths[i]=std::uint8_t(3-z);
            uv[2*i]=real(1-p[0]-x); uv[2*i+1]=real((hi-p[1])/(hi-lo));
        }
        return 0;
    } catch (...) { return 3; }
}
