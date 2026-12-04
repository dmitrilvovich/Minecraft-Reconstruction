#include "mcr/house/render.hpp"
#include "native_json.hpp"
#include <algorithm>
#include <climits>
#include <cmath>
#include <set>

namespace mcr::house {
Board read_board(std::string_view json) {
    using V=picojson::value;using A=picojson::array;
    auto v=detail::json(json);
    auto num=[](const V& x){if(!x.is<double>()||!std::isfinite(x.get<double>()))throw std::invalid_argument("expected finite number");return x.get<double>();};
    auto integer=[](const V& x){if(!x.is<std::int64_t>())throw std::invalid_argument("expected integer");
        auto n=x.get<std::int64_t>();if(n<INT_MIN||n>INT_MAX)throw std::invalid_argument("integer out of range");return int(n);};
    auto arr=[](const V& x,unsigned n)->const A&{if(!x.is<A>()||x.get<A>().size()!=n)throw std::invalid_argument("wrong array length");return x.get<A>();};
    auto xyz=[&](const V& x){auto& a=arr(x,3);return CellPos{integer(a[0]),integer(a[1]),integer(a[2])};};
    if(!v.is<picojson::object>())throw std::invalid_argument("board object");
    Board b;auto& c=b.camera;auto& vp=arr(v.get("viewport"),2);
    auto dim=[&](const V& x){int k=integer(x);if(k<0)throw std::invalid_argument("negative dimension");return unsigned(k);};
    auto w=dim(vp[0]),h=dim(vp[1]);c.window={w,h,0,0,w,h};
    if(v.contains("working_rectangle")){auto& r=arr(v.get("working_rectangle"),4);c.window={w,h,dim(r[0]),dim(r[1]),dim(r[2]),dim(r[3])};}
    c.window.pixel_count();
    auto& eye=arr(v.get("eye"),3);for(int i=0;i<3;++i)c.eye[i]=num(eye[i]);
    c.yaw=num(v.get("yaw"));c.pitch=num(v.get("pitch"));c.vertical_fov=num(v.get("vertical_fov"));
    // Bound fixed per-cell working storage before expanding a user-declared volume.
    const auto limit=(256ull<<20)/(128ull+std::uint64_t(c.window.crop_width)*c.window.crop_height);
    if(v.contains("cells")==v.contains("volume"))throw std::invalid_argument("provide exactly one of cells or volume");
    if(v.contains("cells")){
        const auto& cells=v.get("cells");
        if(!cells.is<A>()||cells.get<A>().empty()||cells.get<A>().size()>limit)throw std::invalid_argument("empty or oversized cell ledger");
        for(const auto& p:cells.get<A>())b.cells.push_back(xyz(p));
        if(std::set<CellPos>(b.cells.begin(),b.cells.end()).size()!=b.cells.size())throw std::invalid_argument("duplicate cells");
        for(int k=0;k<3;++k){auto [l,u]=std::minmax_element(b.cells.begin(),b.cells.end(),[&](auto a,auto b){return a[k]<b[k];});
            if(std::int64_t((*u)[k])-(*l)[k]+1>INT_MAX)throw std::invalid_argument("unrepresentable structure extent");}
    }else{
        const auto& vol=v.get("volume");
        if(!vol.is<picojson::object>()||vol.get<picojson::object>().size()!=2)throw std::invalid_argument("volume requires origin and size");
        auto o=xyz(vol.get("origin")),d=xyz(vol.get("size"));std::uint64_t n=1;
        for(int k=0;k<3;++k){
            if(d[k]<=0||std::uint64_t(d[k])>limit/n||std::int64_t(o[k])+d[k]-1>INT_MAX)
                throw std::invalid_argument("invalid or oversized volume");
            n*=d[k];
        }
        b.cells.reserve(std::size_t(n));
        for(int y=0;y<d[1];++y)for(int z=0;z<d[2];++z)for(int x=0;x<d[0];++x)b.cells.push_back({o[0]+x,o[1]+y,o[2]+z});
    }
    return b;
}
}
