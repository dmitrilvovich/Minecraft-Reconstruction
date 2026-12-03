#include "mcr/house/pipeline.hpp"
#include "count.hpp"
#include <algorithm>
#include <bit>
#include <climits>
#include <stdexcept>

namespace mcr::house {
namespace {
void require(bool ok,const char* why){if(!ok)throw std::invalid_argument(why);}
void check_set(const Result& r,std::size_t n){
    require(r.certified&&r.best_cost==r.global_lower&&r.frontier.empty()&&r.supported_masks&&r.optimal_scene_count,"export requires a closed, certified optimum");
    require(r.initial_domains==Box(n,all_states)&&r.initial_worlds==detail::Count::volume(r.initial_domains).str(),"conditional or incomplete initial board");
    require(r.witness.size()==n&&r.variant.size()==n&&!r.boxes.empty(),"incomplete witness or set");
    for(int s:r.witness)require(s>=0&&s<states,"invalid witness");
    Box masks(n,0);detail::Count total;bool member=false;
    for(std::size_t j=0;j<r.boxes.size();++j){
        const auto& b=r.boxes[j];require(b.size()==n,"box dimension");bool joint=true;
        for(std::size_t i=0;i<n;++i){require(b[i]>0&&b[i]<=all_states,"illegal box");masks[i]|=b[i];joint&=bool(b[i]&(1<<r.witness[i]));}
        member|=joint;total.add(detail::Count::volume(b));
        for(std::size_t k=0;k<j;++k){bool apart=false;for(std::size_t i=0;i<n;++i)if(!(b[i]&r.boxes[k][i])){apart=true;break;}
            require(apart,"overlapping optimum boxes");}
    }
    require(member && masks==*r.supported_masks && total.str()==*r.optimal_scene_count,"wrong joint membership, marginals or optimum count");
}
struct Nbt {
    Bytes out;
    void integer(unsigned v,int n=4){while(n--)out.push_back(std::uint8_t(v>>(8*n)));}
    void str(std::string_view s){require(s.size()<=65535,"NBT string size");integer(unsigned(s.size()),2);out.insert(out.end(),s.begin(),s.end());}
    void tag(int type,std::string_view name){out.push_back(std::uint8_t(type));str(name);}
    void list(std::string_view name,int type,unsigned n){tag(9,name);out.push_back(std::uint8_t(type));integer(n);}
    void xyz(std::string_view name,CellPos pos){list(name,3,3);for(auto v:pos)integer(v);}
    void text(std::string_view key,std::string_view v){tag(8,key);str(v);}
    void end(){out.push_back(0);}
    void state(const std::string& s){
        auto p=s.find('[');auto name=s.substr(0,p);require(!name.empty()&&name.find_first_not_of("abcdefghijklmnopqrstuvwxyz_")==std::string::npos,"invalid state id");
        text("Name","minecraft:"+name);
        if(p!=std::string::npos){auto props=s.substr(p);require(name.ends_with("_slab")&&(props=="[type=bottom,waterlogged=false]"||props=="[type=top,waterlogged=false]"),"invalid slab properties");
            tag(10,"Properties");text("type",props[6]=='b'?"bottom":"top");text("waterlogged","false");end();}
        end();
    }
};
}
Structure export_structure(const Reconstruction& rec,std::string_view expected,ExportMode mode){
    require(rec.identity()==expected,"mismatched result identity");
    require(mode==ExportMode::supported||mode==ExportMode::witness,"unknown export mode");
    auto& cells=rec.cells();auto& names=rec.ledger();const auto& r=rec.result();
    check_set(r,cells.size());require(!cells.empty()&&cells.size()<=INT_MAX&&std::set<CellPos>(cells.begin(),cells.end()).size()==cells.size(),"invalid board");
    require(names[0]=="air"&&std::set<std::string>(names.begin(),names.end()).size()==states,"invalid state ledger");
    Structure s;s.origin=cells[0];auto hi=s.origin;
    std::vector<std::size_t> included;std::set<int> palette;
    for(std::size_t i=0;i<cells.size();++i){
        for(int j=0;j<3;++j){s.origin[j]=std::min(s.origin[j],cells[i][j]);hi[j]=std::max(hi[j],cells[i][j]);}
        if(mode==ExportMode::supported&&!std::has_single_bit(unsigned(r.supported_masks->at(i))))continue;
        included.push_back(i);palette.insert(r.witness[i]);s.air+=r.witness[i]==0;
    }
    std::size_t volume=1;
    for(int j=0;j<3;++j){auto d=std::int64_t(hi[j])-s.origin[j]+1;require(d<=INT_MAX&&std::uint64_t(d)<=cells.size()/volume,"invalid board extents");s.size[j]=int(d);volume*=std::size_t(d);}
    require(volume==cells.size(),"sparse board");s.listed=included.size();
    Nbt n;n.tag(10,"");n.tag(3,"DataVersion");n.integer(5023);n.xyz("size",s.size);
    n.list("palette",10,unsigned(palette.size()));for(auto id:palette)n.state(names[id]);
    n.list("blocks",10,unsigned(s.listed));for(auto i:included){CellPos xyz=cells[i];for(int j=0;j<3;++j)xyz[j]-=s.origin[j];n.xyz("pos",xyz);
        n.tag(3,"state");n.integer(unsigned(std::distance(palette.begin(),palette.find(r.witness[i]))));n.end();}
    n.list("entities",10,0);n.end();s.nbt=gzip(n.out);return s;
}
} // namespace mcr::house
