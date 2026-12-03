#include "mcr/house/render.hpp"
#include <algorithm>
#include <cmath>
#include <numbers>
#include <set>
#include <stdexcept>

namespace mcr::house {
namespace {
constexpr double eps=1e-9;
constexpr std::array<int,3> low_face{3,5,1},high_face{2,4,0};
double dot(const Vector3& a,const Vector3& b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
}
Camera::Camera(CameraSpec s):spec(s) {
    const auto w=s.window;w.pixel_count();
    if(w.width!=640 || w.height!=480 || w.crop_width!=256 || w.crop_height!=256)
        throw std::invalid_argument("expected enclosed 256-square in 640x480");
    constexpr double rad=std::numbers::pi/180.;
    const double y=s.yaw*rad,p=s.pitch*rad;
    focal=w.height/(2*std::tan(s.vertical_fov*rad/2));
    if(!std::isfinite(y)||!std::isfinite(p)||!std::isfinite(focal)||focal<=0 ||
       !std::all_of(s.eye.begin(),s.eye.end(),[](double v){return std::isfinite(v);}))
        throw std::invalid_argument("invalid camera");
    forward={-std::sin(y)*std::cos(p),-std::sin(p),std::cos(y)*std::cos(p)};
    right={-std::cos(y),0,-std::sin(y)};
    for(Vector3* v:{&forward,&right}) for(auto& q:*v) if(std::abs(q)<1e-14) q=0;
    for(int i=0;i<3;++i) down[i]=forward[(i+1)%3]*right[(i+2)%3]-forward[(i+2)%3]*right[(i+1)%3];
    for(int i=0;i<3;++i) {
        matrix[0][i]=right[i]*focal+w.width/2.*forward[i];
        matrix[1][i]=down[i]*focal+w.height/2.*forward[i];
        matrix[2][i]=forward[i]; horizon[i]=(std::abs(right[i])+std::abs(down[i]))/(2*focal);
    }
}
Vector3 Camera::ray(int x,int y) const {
    Vector3 r; for(int i=0;i<3;++i) r[i]=forward[i]+(x+.5-spec.window.width/2.)*right[i]/focal+
                                                  (y+.5-spec.window.height/2.)*down[i]/focal;
    return r;
}
Intersection Camera::intersect(const Vector3& r,const CellPos& cell,Shape shape) const {
    Vector3 enter; double leave=std::numeric_limits<double>::infinity(); bool on_plane=false;
    for(int i=0;i<3;++i) {
        double lo=double(cell[i])+(i==1?heights[shape][0]:0),hi=double(cell[i])+(i==1?heights[shape][1]:1);
        const double eye=spec.eye[i];
        if(std::abs(r[i])<1e-13) {
            if(eye<lo-eps || eye>hi+eps) return {};
            enter[i]=-std::numeric_limits<double>::infinity();
            on_plane|=std::abs(eye-lo)<eps || std::abs(eye-hi)<eps;
        } else {
            const double a=(lo-eye)/r[i],b=(hi-eye)/r[i];
            enter[i]=std::min(a,b); leave=std::min(leave,std::max(a,b));
        }
    }
    const auto it=std::max_element(enter.begin(),enter.end()); // first axis wins a tie
    const int axis=int(it-enter.begin()); const double e=*it;
    if(!(e>eps && e<=leave+eps)) return {};
    const bool tangent=on_plane || e>=leave-eps ||
        std::count_if(enter.begin(),enter.end(),[&](double t){return std::abs(t-e)<eps;})>1;
    return {e,leave,static_cast<std::int8_t>(r[axis]>0?low_face[axis]:high_face[axis]),
            static_cast<std::uint8_t>(int(tangent)+2*int(std::abs(r[axis])<=horizon[axis]+1e-12))};
}
std::uint8_t GeometryPixel::reason(const Directions& supported) const {
    std::uint8_t r=0; for(const auto& hit:shapes) if(hit.face>=0) {
        r|=hit.flags;if(!supported[std::size_t(hit.face)]) r|=4;
    }
    return r;
}
CellGeometry Camera::project(const CellPos& c) const {
    const auto w=spec.window; const int rx=int(w.x),ry=int(w.y);
    double l=rx+256,t=ry+256,b=ry,r=rx;
    for(int corner=0;corner<8;++corner) {
        Vector3 q;for(int i=0;i<3;++i) q[i]=double(c[i])+((corner>>i)&1)-spec.eye[i];
        const double z=dot(matrix[2],q);if(z<=eps) throw std::invalid_argument("camera intersects/behind candidate");
        const double x=dot(matrix[0],q)/z,y=dot(matrix[1],q)/z;
        l=std::min(l,x);r=std::max(r,x);t=std::min(t,y);b=std::max(b,y);
    }
    if(l<rx-eps||r>rx+256+eps||t<ry-eps||b>ry+256+eps)
        throw std::invalid_argument("candidate silhouette leaves working rectangle");
    CellGeometry out{c,{}};
    // A convex box entirely in front of the eye projects inside its eight screen corners.
    // Include a spare border on both sides; classification still uses the physical ray test.
    for(int y=std::max(ry,int(std::floor(t))-1);y<std::min(ry+256,int(std::ceil(b))+1);++y)
        for(int x=std::max(rx,int(std::floor(l))-1);x<std::min(rx+256,int(std::ceil(r))+1);++x) {
            const auto v=ray(x,y);auto full=intersect(v,c,cube);if(full.face<0) continue;
            GeometryPixel p{static_cast<std::uint32_t>((y-ry)*256+x-rx),
                            {full,intersect(v,c,bottom_slab),intersect(v,c,top_slab)}};
            for(const auto& h:p.shapes) if(h.face>=0 && (h.entry<full.entry-eps || h.exit>full.exit+eps))
                throw std::invalid_argument("shape escapes cell");
            out.pixels.push_back(p);
        }
    return out;
}
std::vector<CellGeometry> geometry(const Camera& c,std::span<const CellPos> cells) {
    if(cells.empty()||std::set<CellPos>(cells.begin(),cells.end()).size()!=cells.size())
        throw std::invalid_argument("distinct integer cells required");
    std::vector<CellGeometry> out;out.reserve(cells.size());
    for(auto pos:cells) out.push_back(c.project(pos));
    return out;
}
} // namespace mcr::house
