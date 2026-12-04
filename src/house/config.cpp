#include "mcr/house/pipeline.hpp"
#include "native_json.hpp"
#include <algorithm>
#include <cmath>

namespace mcr::house {
namespace {
using V=picojson::value;using O=picojson::object;using A=picojson::array;
void fields(const V& v,std::initializer_list<std::string_view> allowed){
    if(!v.is<O>())throw std::invalid_argument("expected configuration object");
    for(auto& [k,x]:v.get<O>())if(std::find(allowed.begin(),allowed.end(),k)==allowed.end())
        throw std::invalid_argument("unknown configuration field: "+k);
}
std::string string(const V& v){if(!v.is<std::string>()||v.get<std::string>().empty())throw std::invalid_argument("expected nonempty string");return v.get<std::string>();}
std::uint64_t natural(const V& v){if(!v.is<std::int64_t>()||v.get<std::int64_t>()<0)throw std::invalid_argument("expected nonnegative integer");return std::uint64_t(v.get<std::int64_t>());}
}
SingleImageConfig read_single_config(std::string_view raw){
    auto j=detail::json(raw);fields(j,{"schema","asset_lock","board","capture","sampler","budget","exclude_rectangles"});
    if(string(j.get("schema"))!="mcr.single-image.v1")throw std::invalid_argument("expected mcr.single-image.v1");
    SingleImageConfig c;c.asset_lock=string(j.get("asset_lock"));const auto& board=j.get("board");
    fields(board,{"viewport","working_rectangle","eye","yaw","pitch","vertical_fov","cells","volume"});
    c.board=read_board(board.serialize());Camera check(c.board.camera,Camera::Coverage::clipped);
    if(c.board.camera.window.pixel_count()>max_frame_pixels)throw std::invalid_argument("capture raster too large");
    const auto& cap=j.get("capture");fields(cap,{"background","target","background_repeat","target_repeat","controls"});
    c.roles.background=string(cap.get("background"));c.roles.target=string(cap.get("target"));
    if(cap.contains("background_repeat"))c.roles.background_repeat=string(cap.get("background_repeat"));
    if(cap.contains("target_repeat"))c.roles.target_repeat=string(cap.get("target_repeat"));
    const auto& controls=cap.get("controls");fields(controls,{"south","east","down","up"});
    if(controls.get<O>().empty())throw std::invalid_argument("at least one isolated oak control required");
    for(int f:{0,2,5,4}){std::string name(face_names[f]);if(!controls.contains(name))continue;
        const auto& p=controls.get(name);fields(p,{"empty","oak"});c.roles.controls[f]=OakPair{string(p.get("empty")),string(p.get("oak"))};}
    auto method=string(j.get("sampler"));if(method=="nearest")c.sampler=Sampler::nearest;
    else if(method=="footprint")c.sampler=Sampler::footprint;else throw std::invalid_argument("unknown sampler");
    if(j.contains("budget")){const auto& b=j.get("budget");fields(b,{"nodes","seconds"});c.budget.nodes=natural(b.get("nodes"));
        const auto& s=b.get("seconds");if(!s.is<double>()||!std::isfinite(s.get<double>())||s.get<double>()<0)throw std::invalid_argument("invalid seconds budget");c.budget.seconds=s.get<double>();}
    if(j.contains("exclude_rectangles")){const auto& list=j.get("exclude_rectangles");if(!list.is<A>())throw std::invalid_argument("expected exclude_rectangles array");
        for(auto& v:list.get<A>()){if(!v.is<A>()||v.get<A>().size()!=4)throw std::invalid_argument("expected exclusion x,y,width,height");
            std::array<unsigned,4> rect{};for(unsigned k=0;k<4;++k){auto n=natural(v.get(k));if(n>UINT32_MAX)throw std::invalid_argument("rectangle overflow");rect[k]=unsigned(n);}
            c.excluded_rectangles.push_back(rect);}}
    return c;
}
Bytes scoring_region(const SingleImageConfig& c){
    const auto w=c.board.camera.window;Bytes m(w.pixel_count(),0);
    auto fill=[&](unsigned x,unsigned y,unsigned dx,unsigned dy,std::uint8_t v){
        if(!dx||!dy||x>w.width||y>w.height||dx>w.width-x||dy>w.height-y)throw std::invalid_argument("rectangle outside viewport");
        for(unsigned row=y;row<y+dy;++row)std::fill_n(m.begin()+std::size_t(row)*w.width+x,dx,v);};
    fill(w.x,w.y,w.crop_width,w.crop_height,1);
    for(auto [x,y,dx,dy]:c.excluded_rectangles)fill(x,y,dx,dy,0);
    return m;
}
}
