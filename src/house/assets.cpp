#include "mcr/house/render.hpp"
#include "digest.hpp"
#include "native_json.hpp"
#include "render_math.hpp"
#include "lodepng.h"
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <locale>
#include <set>
#include <sstream>
#include <stdexcept>

namespace mcr::house {
namespace {
using Json=picojson::value;
using Object=picojson::object;
using Array=picojson::array;
using Bytes=std::vector<std::uint8_t>;
void require(bool b,const std::string& msg){if(!b)throw std::invalid_argument(msg);}
std::string_view as_text(const Bytes& b){return {reinterpret_cast<const char*>(b.data()),b.size()};}
std::string hash(std::string_view s){return detail::sha256({reinterpret_cast<const std::uint8_t*>(s.data()),s.size()});}
const Json& prop(const Json& v,std::string_view k){return v.get<Object>().at(std::string(k));}
std::string str(const Json& v){return v.get<std::string>();}
const Array& arr(const Json& v){return v.get<Array>();}
bool has(const Json& v,const std::string& k){return v.get<Object>().count(k)!=0;}
std::string quote(const std::string& s){
    std::string out="\"";for(unsigned char c:s){
        require(c>=32 && c<127,"non-ASCII asset string outside pinned pack");
        if(c=='"'||c=='\\')out+='\\';
        out+=char(c);
    }return out+'"';
}
// Same sorted, compact JSON digest as the lock writer. Uninterpreted display transforms
// are covered too. Preserve the integer/float distinction and shortest round-trip decimals.
std::string canonical(const Json& v){
    if(v.is<Object>()){std::string s="{";for(auto& [k,x]:v.get<Object>()){if(s.size()>1)s+=',';s+=quote(k)+":"+canonical(x);}return s+"}";}
    if(v.is<Array>()){std::string s="[";for(const auto& x:arr(v)){if(s.size()>1)s+=',';s+=canonical(x);}return s+"]";}
    if(v.is<std::string>())return quote(str(v));
    if(v.is<std::int64_t>())return std::to_string(v.get<std::int64_t>());
    if(v.is<double>()){
        const double x=v.get<double>();
        for(int n=1;n<=17;++n){
            std::ostringstream o;o.imbue(std::locale::classic());o<<std::setprecision(n)<<x;
            std::string s=o.str();std::istringstream in(s);in.imbue(std::locale::classic());double y;
            if(in>>y && y==x){if(s.find_first_of(".eE")==s.npos)s+=".0";return s;}
        }throw std::invalid_argument("unrepresentable pinned number");
    }
    return v.serialize();
}
Object lock(std::string_view source){
    require(hash(source)=="06d59fab29bbaa7c9772b7c6cc8a43eb084dbeff1cec95533dd22950a9223450","wrong Java 26.3 asset manifest");
    return detail::json(source).get<Object>();
}
std::string key(std::string name){if(name.starts_with("minecraft:"))name.erase(0,10);return name;}
std::vector<std::uint8_t> rgba(std::span<const std::uint8_t> png,unsigned width,unsigned height,bool screenshot){
    unsigned w=0,h=0;lodepng::State state;
    unsigned err=lodepng_inspect(&w,&h,&state,png.data(),png.size());
    require(!err && w==width && h==height,"invalid PNG header or dimensions");
    const auto& info=state.info_png;
    if(screenshot)require(info.color.bitdepth==8 && (info.color.colortype==LCT_RGB||info.color.colortype==LCT_RGBA)
                         && !info.interlace_method,"expected noninterlaced RGB(A)8 frame");
    std::vector<std::uint8_t> out;
    err=lodepng::decode(out,w,h,state,png.data(),png.size());require(!err,"PNG decode: "+std::string(lodepng_error_text(err)));
    for(std::size_t i=3;i<out.size();i+=4)require(out[i]==255,"transparent pixels unsupported");
    return out;
}
struct Model {Array elements;Object slots;};
Model inherit(const std::map<std::string,Json>& models,std::string name,std::set<std::string>& visited){
    require(visited.insert(name).second,"cyclic model parent");const auto& v=models.at(key(name));
    Model r;if(has(v,"parent"))r=inherit(models,str(prop(v,"parent")),visited);
    if(has(v,"elements"))r.elements=arr(prop(v,"elements"));
    if(has(v,"textures"))for(auto& [k,x]:prop(v,"textures").get<Object>())r.slots[k]=x;
    return r;
}
FaceRecipe recipe(int face,int rot,const Json& el,const Object& slots,Shape shape,const std::map<std::string,std::size_t>& textures) {
    static constexpr std::array<int,6> opposite{1,0,3,2,4,5};
    const int local=rot==180?opposite[face]:face;
    auto world=detail::frame(face,shape),model=detail::frame(local,shape);
    const auto& spec=prop(prop(el,"faces"),std::string(face_names[local]));
    for(const auto& [k,v]:spec.get<Object>())require(k=="texture"||k=="uv"||k=="rotation"||k=="cullface","unlocked face property");
    require(!has(spec,"rotation") || prop(spec,"rotation").get<double>()==0,"unlocked UV rotation");
    std::array<double,4> rect=local<4?std::array<double,4>{0,16*(1-heights[shape][1]),16,16*(1-heights[shape][0])}
                                         :std::array<double,4>{0,0,16,16};
    if(has(spec,"uv")){const auto& uv=arr(prop(spec,"uv"));require(uv.size()==4,"UV rectangle");for(int i=0;i<4;++i)rect[i]=uv[i].get<double>();}
    auto [a,b,c,d]=rect;
    require(*std::min_element(rect.begin(),rect.end())>=0 && *std::max_element(rect.begin(),rect.end())<=16 && a!=c && b!=d,"invalid UV rectangle");
    std::array<std::array<double,2>,3> uv;
    for(int p=0;p<3;++p){
        auto q=world.origin;
        for(int i=0;i<3;++i){if(p==1)q[i]+=world.u[i];if(p==2)q[i]+=world.v[i];if(rot && i!=1)q[i]=1-q[i];q[i]-=model.origin[i];}
        uv[p]={a+(c-a)*detail::dot3(q,model.u)/detail::dot3(model.u,model.u),b+(d-b)*detail::dot3(q,model.v)/detail::dot3(model.v,model.v)};
    }
    Matrix3 affine{};affine[2][2]=1;for(int i=0;i<2;++i)affine[i]={uv[1][i]-uv[0][i],uv[2][i]-uv[0][i],uv[0][i]};
    auto texture=str(prop(spec,"texture"));std::set<std::string> visited;
    while(texture.starts_with('#')){require(visited.insert(texture).second,"cyclic texture slot");texture=str(slots.at(texture.substr(1)));}
    return {affine,{std::min(a,c),std::min(b,d),std::max(a,c),std::max(b,d)},textures.at(key(texture))};
}
} // namespace
std::vector<std::string> locked_asset_names(std::string_view text){
    std::vector<std::string> out;for(auto& [k,v]:lock(text))out.push_back(k);return out;
}
std::vector<Rgb8> decode_frame(std::span<const std::uint8_t> png,unsigned width,unsigned height){
    const auto data=rgba(png,width,height,true);std::vector<Rgb8> out(data.size()/4);
    for(std::size_t i=0;i<out.size();++i)std::copy_n(data.begin()+4*i,3,out[i].begin());
    return out;
}
Catalog prepare_catalog(std::string_view text,const AssetBytes& files){
    Catalog out;std::map<std::string,Json> states_json,models;std::map<std::string,std::size_t> textures;
    for(auto& [name,expect]:lock(text)){
        const auto& bytes=files.at(name);auto rel=name.substr(std::string("assets/minecraft/").size());
        auto slash=rel.find('/');auto id=rel.substr(slash+1,rel.rfind('.')-slash-1);
        if(rel.starts_with("textures/")){
            auto data=rgba(bytes,16,16,false);require(detail::sha256(data)==str(expect),"26.3 RGBA mismatch: "+name);
            textures[id]=out.textures.size();auto& tex=out.textures.emplace_back();
            for(int i=0;i<256;++i)std::copy_n(data.begin()+4*i,3,tex[i].begin());
        }else{
            auto v=detail::json(as_text(bytes));require(hash(canonical(v))==str(expect),"26.3 JSON mismatch: "+name);
            (rel.starts_with("models/")?models:states_json)[id]=std::move(v);
        }
    }
    const std::array<std::array<std::string,2>,4> families{{{"oak_planks","oak_slab"},{"spruce_planks","spruce_slab"},{"stone","stone_slab"},{"stone_bricks","stone_brick_slab"}}};
    out.names[0]="air";int state=1,column=1;
    for(const auto& family:families)for(int sh=0;sh<3;++sh,++state){
        auto shape=static_cast<Shape>(sh);const auto& name=family[sh!=0];std::string part=sh==1?"bottom":"top";
        out.names[state]=name+(sh?"[type="+part+",waterlogged=false]":"");
        const auto& v=prop(prop(states_json.at(name),"variants"),sh?"type="+part:"");
        Array rows=v.is<Array>()?arr(v):Array{v};
        require(rows.size()==(state==7?4u:1u),"unlocked variant ledger");
        for(const auto& var:rows){
            int rot=has(var,"y")?int(prop(var,"y").get<double>()):0;
            require((!has(var,"x")||prop(var,"x").get<double>()==0)&&(!has(var,"uvlock")||!prop(var,"uvlock").get<bool>())&&(rot==0||rot==180),"unlocked blockstate rotation");
            std::set<std::string> path;auto model=inherit(models,str(prop(var,"model")),path);
            require(model.elements.size()==1,"expected one element");const auto& e=model.elements.front();
            require(e.get<Object>().size()==3 && prop(e,"faces").get<Object>().size()==6,"unlocked element properties");
            const auto& lo=arr(prop(e,"from"));const auto& hi=arr(prop(e,"to"));
            require(lo.size()==3&&hi.size()==3&&lo[0].get<double>()==0&&lo[2].get<double>()==0&&hi[0].get<double>()==16&&hi[2].get<double>()==16&&
                    lo[1].get<double>()==16*heights[shape][0]&&hi[1].get<double>()==16*heights[shape][1],"unlocked shape");
            auto& m=out.model[column++];m.shape=shape;
            for(int f=0;f<6;++f)m.faces[f]=recipe(f,rot,e,model.slots,shape,textures);
        }
    }
    return out;
}
} // namespace mcr::house
