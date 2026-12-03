#include "mcr/house/image_factors.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string_view>

using namespace mcr::house;
namespace {
void check(bool ok,std::string_view message) {if (!ok) throw std::runtime_error(std::string(message));}
template<class F> void rejects(F fn) {try {fn();} catch (const std::invalid_argument&) {return;}throw std::runtime_error("invalid input accepted");}
constexpr double inf=std::numeric_limits<double>::infinity();
ProjectedSample sample(std::uint32_t p,double a,double b,std::array<bool,3> hit={true,true,true}) {
    ProjectedSample s{};s.pixel=p;s.near_depth=a;s.far_depth=b;
    for (std::size_t k=0;k<3;++k) s.depth[k]=hit[k]?a:inf;
    return s;
}
ProjectedCell cell(std::size_t pixels) {return {std::vector<std::uint8_t>(pixels,1),{}};}
constexpr std::array<int,16> small_loss{0,1,4,9,16,25,36,49,64,80,96,112,128,144,160,176};

void mask_and_costs() {
    const ImageWindow w{7,2,1,0,4,2};
    std::vector<Rgb8> bg(14),target(14);
    bg[0]={1,9,8};target[0]={10,1,1};bg[13]={0,255,0};target[13]={255,0,0}; // exterior: 193+8032
    bg[11]={7,8,9}; // eligible but no owners: 193
    bg[2]=bg[8]={255,255,255}; // excluded by different cells
    bg[1]={9,0,0};bg[10]={8,0,0}; // active background: 80+64
    std::vector<ProjectedCell> c(2,cell(8));c[0].eligible[1]=0;c[1].eligible[4]=0;
    auto a=sample(0,1,2,{true,false,false}),b=sample(6,1,2,{true,false,false});
    for (int v=0;v<16;++v) {a.rgb[v][0]=static_cast<std::uint8_t>(v);b.rgb[v][0]=static_cast<std::uint8_t>(15-v);}
    c[0].samples={b,sample(1,2,5),a,sample(4,2,5)};
    c[1].samples={sample(4,2,5),sample(1,2,5)}; // overlaps on excluded centers do not reject the problem
    auto f=compile_image(w,c,bg,target);
    check(f.crop_eligible==std::vector<std::uint8_t>{1,0,1,1,0,1,1,1} && f.active_pixels==2,"mask intersection/crop stride");
    check(f.constant==8418 && f.groups.size()==1 && f.groups[0].background==144,"constant vs active background");
    auto& g=f.groups[0];check(g.front_to_back.size()==1,"group aggregation");
    auto& e=g.front_to_back[0];check(e.cell==0 && e.hit_mask==1170,"full cubes only");
    for(int v=0;v<16;++v) check(e.cost[v]==small_loss[v]+small_loss[15-v],"ordered raw column or Huber boundary");
    auto problem=f.problem();
    for (int s=0;s<13;++s) check(problem.exact(Box{0,s}).first==8418+144,"absent owner constrained a state");
}
void ordering() {
    const ImageWindow w{6,1,0,0,6,1};std::vector<ProjectedCell> c(3,cell(6));std::vector<Rgb8> img(6);
    auto full=[](unsigned p,double z){return sample(p,z,z+1,{true,false,false});};
    auto bottom=[](unsigned p,double z){return sample(p,z,z+1,{false,true,false});};
    auto top=[](unsigned p,double z){return sample(p,z,z+1,{false,false,true});};
    c[0].samples={full(5,1),full(1,4),top(3,1),full(2,1),full(4,1)};
    c[1].samples={bottom(4,2),sample(1,2,3),bottom(5,4)};
    c[2].samples={top(0,2)};
    auto f=compile_image(w,c,img,img);std::vector<std::vector<std::pair<int,int>>> keys;
    for (const auto& g:f.groups) {auto& k=keys.emplace_back(); for (auto& e:g.front_to_back) k.emplace_back(e.cell,e.hit_mask);}
    check(keys==decltype(keys){{{0,1170}},{{0,1170},{1,2340}},{{0,4680}},{{1,8190},{0,1170}},{{2,4680}}},
          "depth order, prefix order, state mask or merging");
    // Duplicate masks are not geometry: use actual physical intervals; equal near always fails.
    std::vector<ProjectedCell> p(2,cell(1));std::vector<Rgb8> one(1);
    auto build=[&]{return compile_image({1,1,0,0,1,1},p,one,one);};
    p[0].samples={sample(0,2,3)};p[1].samples={sample(0,1,2+1e-9)};
    check(build().groups[0].front_to_back[0].cell==1,"allowed overlap tolerance or reversed owner order");
    p[1].samples[0].far_depth=std::nextafter(2+1e-9,inf);rejects(build);
    p[1].samples[0]=sample(0,2,2);rejects(build);
    p[1].samples={};p[0].samples.push_back(sample(0,5,6));rejects(build);
}
void coherence_and_hidden() {
    const ImageWindow w{2,1,0,0,2,1};std::vector<ProjectedCell> c(2,cell(2));
    auto a=sample(0,1,2),b=sample(1,1,2);a.rgb.fill({255,0,0});b.rgb=a.rgb;
    a.rgb[7]={0,0,0};b.rgb[7]={12,0,0};a.rgb[8]={10,0,0};b.rgb[8]={0,0,0};
    c[0].samples={a,b};c[1].samples={sample(1,2,3)};
    std::vector<Rgb8> plate(2,{255,0,0}),target(2);
    auto f=compile_image(w,c,plate,target);auto p=f.problem();
    // Per-pixel independent variants would score zero. One coherent stone variant costs min(128,96,...).
    auto ans=search(p,{all_states,all_states});
    check(f.groups.size()==2 && ans.certified && ans.best_cost==96 && ans.variant[0]==1 &&
          ans.supported_masks==Box{1<<7,8191} && ans.optimal_scene_count=="13","coherence / fully occluded alternatives");
}
void empty_and_wide() {
    // An eligible background-only image has no active groups; cost exceeds unsigned 32 bits.
    const ImageWindow w{400001,1,0,0,1,1};std::vector<Rgb8> bg(w.pixel_count(),{255,255,255}),im(bg.size());
    std::vector<ProjectedCell> c(1,cell(1));auto f=compile_image(w,c,bg,im);
    auto r=search(f.problem(),{all_states});
    check(f.groups.empty() && f.constant==Score{12048}*400001 && r.best_cost==f.constant &&
          r.optimal_scene_count=="13","wide constant/empty groups");
    c[0].eligible[0]=0;c[0].samples={sample(0,1,2)};
    std::vector<Rgb8> one(1,{255,255,255}),zero(1);
    auto none=compile_image({1,1,0,0,1,1},c,one,zero);
    check(none.constant==0 && none.groups.empty() && !none.active_pixels && none.problem().exact(Box{12}).first==0,"fully excluded");
    c[0].eligible.clear();rejects([&]{compile_image({1,1,0,0,1,1},c,one,zero);});
    rejects([&]{compile_image({1,1,1,0,1,1},c,one,zero);});
    c[0]=cell(1);c[0].samples={sample(1,1,2)};rejects([&]{compile_image({1,1,0,0,1,1},c,one,zero);});
}
}
int main() {
    try {mask_and_costs();ordering();coherence_and_hidden();empty_and_wide();
         std::cout<<"Image factors passed: ordered owners, overlap tolerance, masks, Huber costs, hidden states, 64-bit sum.\n";}
    catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}
}
