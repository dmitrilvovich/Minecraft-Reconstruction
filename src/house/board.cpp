#include "mcr/house/render.hpp"
#include "native_json.hpp"
#include <cmath>
#include <stdexcept>
namespace mcr::house {
Board read_board(std::string_view json) {
    auto v=detail::json(json);
    auto num=[](const picojson::value& x){if(!x.is<double>()||!std::isfinite(x.get<double>())) throw std::invalid_argument("expected number");return x.get<double>();};
    auto integer=[&](const picojson::value& x){if(!x.is<std::int64_t>()) throw std::invalid_argument("expected integer");auto n=x.get<std::int64_t>();if(n<std::numeric_limits<int>::min()||n>std::numeric_limits<int>::max()) throw std::invalid_argument("expected integer");return int(n);};
    auto arr=[](const picojson::value& x,unsigned n)->const picojson::array&{if(!x.is<picojson::array>()||x.get<picojson::array>().size()!=n) throw std::invalid_argument("wrong array length");return x.get<picojson::array>();};
    if(!v.is<picojson::object>())throw std::invalid_argument("board object");
    Board b;auto& c=b.camera;const auto& vp=arr(v.get("viewport"),2);const auto& rect=arr(v.get("working_rectangle"),4);
    auto dim=[&](const picojson::value& x){int k=integer(x);if(k<0)throw std::invalid_argument("negative dimension");return std::uint32_t(k);};
    c.window={dim(vp[0]),dim(vp[1]),dim(rect[0]),dim(rect[1]),dim(rect[2]),dim(rect[3])};
    const auto& eye=arr(v.get("eye"),3);for(int i=0;i<3;++i)c.eye[i]=num(eye[i]);
    c.yaw=num(v.get("yaw"));c.pitch=num(v.get("pitch"));c.vertical_fov=num(v.get("vertical_fov"));
    if(!v.get("cells").is<picojson::array>())throw std::invalid_argument("cell ledger");
    for(const auto& p:v.get("cells").get<picojson::array>()){const auto& a=arr(p,3);b.cells.push_back({integer(a[0]),integer(a[1]),integer(a[2])});}
    return b;
}
}
