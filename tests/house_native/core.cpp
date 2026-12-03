#include "mcr/house/pipeline.hpp"
#include "lodepng.h"
#include <algorithm>
#include <iostream>
#include <stdexcept>
using namespace mcr::house;
namespace {
void check(bool ok){if(!ok)throw std::runtime_error("unexpected pipeline result");}
template<class F> void rejects(F f){try{f();}catch(const std::exception&){return;}throw std::runtime_error("invalid input accepted");}
void patch(Bytes& b,std::size_t i,unsigned v,int n){while(n--){b.at(i++)=v&255;v>>=8;}}
std::size_t find(ByteView b,std::string_view tag){auto it=std::search(b.begin(),b.end(),tag.begin(),tag.end());check(it!=b.end());return it-b.begin();}
void capture_cases(){
    Bytes black(640*480*3);auto frame=png(black,640,480,true);
    Files f;for(auto n:{"a","a_repeat","b","b_repeat","empty_house","empty_end"})f[std::string(n)+".png"]=frame;
    for(auto n:{"south","east","up","down"})for(auto p:{"empty_","oak_"})f[std::string(p)+n+".png"]=frame;
    auto archive=stored_zip(f);auto cap=intake(archive);check(cap.originals==f&&cap.frames.at("a.png").size()==640*480&&cap.hashes.at("b.png")==sha(frame));
    f["settings.txt"]=bytes_of("unchanged");f["roof_control.png"]=frame;check(intake(stored_zip(f)).originals.size()==16);
    rejects([&]{intake(archive,"changed camera");});
    auto bad=archive;auto central=find(bad,"PK\x01\x02");auto name=std::string("a.png");auto member=central+46;
    bad[member]='x';rejects([&]{intake(bad);});
    for(std::string other:{"../up","/a.xx","a\\.xx"}){bad=archive;std::copy(other.begin(),other.end(),bad.begin()+member);rejects([&]{intake(bad);});}
    bad=archive;bad[30]='Z';rejects([&]{intake(bad);}); // local and central names disagree
    bad=archive;patch(bad,central+38,0120777u<<16,4);rejects([&]{intake(bad);}); // symlink
    bad=archive;patch(bad,central+24,member_limit+1,4);rejects([&]{intake(bad);});
    bad=archive;patch(bad,central+8,1,2);rejects([&]{intake(bad);});
    bad=archive;bad[central+16]^=128;rejects([&]{intake(bad);});
    bad=archive;bad[35]^=128;rejects([&]{intake(bad);}); // actual payload CRC
    bad=archive;bad.pop_back();rejects([&]{intake(bad);});
    bad=archive;bad.push_back(1);rejects([&]{intake(bad);});
    bad=archive;
    for(std::size_t i=0;i+5<bad.size();++i)if(std::equal(name.begin(),name.end(),bad.begin()+i))bad[i]='b';
    rejects([&]{intake(bad);}); // duplicate role, no local/central disagreement
    auto truncated=frame;truncated.pop_back();rejects([&]{capture_png(truncated);});
    auto trailing=frame;trailing.push_back(0);rejects([&]{capture_png(trailing);});
    auto fake=bytes_of("RIFFxxxxWEBP");rejects([&]{capture_png(fake);});
    auto g=png(Bytes(640*480),640,480,false);rejects([&]{capture_png(g);});
    auto tiny=png(Bytes(3),1,1,true);rejects([&]{capture_png(tiny);});
    bad=frame;bad[20]^=1;rejects([&]{capture_png(bad);});
    auto id=find(frame,"IDAT");auto length=std::size_t(frame[id-4])*16777216+frame[id-3]*65536+frame[id-2]*256+frame[id-1];
    bad=frame;bad.insert(bad.begin()+id+4+length-4,0);++length;
    auto big=[&](std::size_t pos,unsigned v){for(int j=0;j<4;++j)bad[pos+j]=std::uint8_t(v>>(24-8*j));};
    big(id-4,unsigned(length));big(id+4+length,lodepng_crc32(bad.data()+id,length+4));rejects([&]{capture_png(bad);}); // valid CRC but extra deflate byte
    black[0]=7;f["empty_end.png"]=png(black,640,480,true);rejects([&]{intake(stored_zip(f));});
}
void export_cases(){
    Edge e{0,all_states-1,{}};e.cost.fill(5);std::vector<Group> groups{{0,{e}}};
    Problem p(2,0,groups);Ledger ledger{"air","oak_planks","oak_slab[type=bottom,waterlogged=false]","oak_slab[type=top,waterlogged=false]",
        "spruce_planks","spruce_slab[type=bottom,waterlogged=false]","spruce_slab[type=top,waterlogged=false]","stone",
        "stone_slab[type=bottom,waterlogged=false]","stone_slab[type=top,waterlogged=false]","stone_bricks",
        "stone_brick_slab[type=bottom,waterlogged=false]","stone_brick_slab[type=top,waterlogged=false]"};
    std::array<CellPos,2> cells{{{-1,10,2},{0,10,2}}};Box domain{all_states,all_states};
    auto solve=[&](Box d,Budget limit){return Reconstruction::solve(p,d,limit,cells,ledger,"live-test");};
    auto r=solve(domain,{});auto supported=export_structure(r,r.identity(),ExportMode::supported),witness=export_structure(r,r.identity(),ExportMode::witness);
    check(r.result().optimal_scene_count=="13"&&supported.origin==cells[0]&&supported.size==CellPos{2,1,1});
    check(supported.listed==1&&supported.air==1&&witness.listed==2&&witness.air==2&&supported.nbt!=witness.nbt&&witness.nbt[0]==31&&witness.nbt[1]==139);
    rejects([&]{export_structure(r,"wrong-image",ExportMode::witness);});
    rejects([&]{export_structure(r,r.identity(),static_cast<ExportMode>(3));});
    auto partial=solve(domain,{0,90});check(!partial.result().certified);rejects([&]{export_structure(partial,partial.identity(),ExportMode::supported);});
    auto restricted=solve({1,1},{});check(restricted.result().certified);rejects([&]{export_structure(restricted,restricted.identity(),ExportMode::witness);});
}
}
int main(){try{capture_cases();export_cases();std::cout<<"capture and export checks passed\n";}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
