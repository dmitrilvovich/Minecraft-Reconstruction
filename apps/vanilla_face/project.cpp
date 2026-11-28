// Controlled south-face capture profile. Work in reflected block-local X so
// right x up = forward; return face-local UV fractions in Minecraft space.
#include "mcr/camera/pinhole.hpp"
#include "mcr/geometry/aabb.hpp"
#include <iostream>
#include <iomanip>
int main(int argc,char**argv) {
    using namespace mcr;
    if(argc!=3) return 2;
    Rational lo(std::stoi(argv[1]),16), hi(std::stoi(argv[2]),16);
    PinholeCamera cam{"south", {Rational(1,2),Rational(1,2),4},{0,0,-1},{-1,0,0},{0,1,0},96,96,240,240,48,48};
    Aabb box({0,lo,0},{1,hi,1});
    auto real=[](Rational x){return double(x.numerator())/x.denominator();};
    std::cout<<std::setprecision(17);
    for(int y=0;y<96;y++) for(int x=0;x<96;x++){
        auto r=cam.pixel(x,95-y);
        auto h=intersect(r,box);
        if(!h){std::cout<<"-1 -1\n";continue;}
        auto p=r.at(h->enter);
        if(p[2]!=1) return 3; // this profile admits only the south face
        std::cout<<real(1-p[0])<<' '<<real((hi-p[1])/(hi-lo))<<'\n';
    }
}
