#pragma once
#include "mcr/house/render.hpp"
#include <algorithm>
#include <cmath>
namespace mcr::house::detail {
struct FaceFrame {Vector3 origin,u,v;};
inline FaceFrame frame(int f,Shape shape) {
    const double lo=heights[shape][0],hi=heights[shape][1],h=hi-lo;
    switch(f){
        case 0:return {{0,hi,1},{1,0,0},{0,-h,0}};
        case 1:return {{1,hi,0},{-1,0,0},{0,-h,0}};
        case 2:return {{1,hi,1},{0,0,-1},{0,-h,0}};
        case 3:return {{0,hi,0},{0,0,1},{0,-h,0}};
        case 4:return {{0,hi,0},{1,0,0},{0,0,1}};
        default:return {{0,lo,1},{1,0,0},{0,0,-1}};
    }
}
inline double dot3(const Vector3& a,const Vector3& b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
inline double round_even(double v){double a=std::floor(v),r=v-a;return a+(r>.5 || (r==.5 && std::fmod(a,2.)!=0));}
inline std::uint8_t gained(double v,double gain,bool stabilize){
    if(stabilize){double q=round_even(v*4)/4;if(std::abs(v-q)<1e-11)v=q;}
    return static_cast<std::uint8_t>(std::clamp(round_even(v*gain),0.,255.));
}
}
