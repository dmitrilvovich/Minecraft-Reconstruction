#include "mcr/house/render.hpp"
#include "render_math.hpp"
#include "digest.hpp"
#include "lodepng.h"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <stdexcept>
using namespace mcr::house;
namespace {
void check(bool b,const char* what){if(!b)throw std::runtime_error(what);}
template<class F>void reject(F fun){try{fun();}catch(const std::exception&){return;}throw std::runtime_error("invalid input accepted");}
CameraSpec south(Vector3 eye={.5,81.5,4}){return {eye,180,0,90,{640,480,192,112,256,256}};}
Catalog asymmetric(){
    Catalog c;c.textures.resize(2);
    for(int y=0;y<16;++y)for(int x=0;x<16;++x){c.textures[0][y*16+x]={std::uint8_t(16+4*x),std::uint8_t(32+4*y),std::uint8_t(80+4*(x^y))};c.textures[1][y*16+x]={240,240,240};}
    for(int v=1;v<16;++v){
        int state=v<=7?v:v<=10?7:v-3;auto& m=c.model[v];m.shape=Shape((state-1)%3);
        for(int f=0;f<6;++f){auto& r=m.faces[f];r.texture=v==1?0:1;
            double t=f<4?16*(1-heights[m.shape][1]):0,b=f<4?16*(1-heights[m.shape][0]):16;
            r.uv={{{16,0,0},{0,b-t,t},{0,0,1}}};r.rect={0,t,16,b};}
    }
    return c;
}
void boundaries(){
    CellPos p{0,81,0};Camera cam(south());auto ray=cam.ray(319,239);check(ray[0]<0&&ray[1]>0&&ray[2]==-1,"screen axes");
    auto center=cam.intersect({0,0,-1},p,cube);check(center.entry==3&&center.exit==4&&center.face==0&&!center.flags,"closed interval");
    auto slab=cam.intersect({0,0,-1},p,bottom_slab);check(slab.flags==1,"parallel on slab division");
    check(cam.intersect({1./6,0,-1},p,cube).flags==1,"tangent at exit");
    check(Camera(south({2,83,2})).intersect({-1,-1,-1},p,cube).face==2,"first-axis face tie");
    check(Camera(south({1.0035,81.5,4})).intersect({-.001,0,-1},p,cube).flags==2,"grazing footprint horizon");
    check(Camera(south({2,81.5,4})).intersect({0,0,-1},p,cube).face==-1,"parallel outside");
    GeometryPixel h{0,{center,slab,{}}};check(h.reason({})==5 && h.reason({true,false,false,false,false,false})==1,"reason bit union");
    reject([&]{cam.project({0,81,4});});reject([&]{cam.project({1000,81,0});});
    std::array<CellPos,2> dup{p,p};reject([&]{geometry(cam,dup);});
    auto s=south();s.vertical_fov=0;reject([&]{Camera bad(s);});
    check(detail::gained(20.5,1,true)==20 && detail::gained(21.5,1,true)==22,"ties to even");
    check(detail::gained(75+3e-13,.82,true)==61 && detail::gained(75+3e-13,.82,false)==62,"pre-gain quarter stabilization");
    check(detail::sha256({})=="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","asset digest");
}
void controls_and_solve(){
    auto c=asymmetric();std::vector<Rgb8> bg(640*480,{1,2,3}),obs=bg;Gains gains;
    const std::array<int,4> dirs{0,2,5,4};const std::array<double,4> ratios{.5,.75,1.,1.25};
    for(int j=0;j<4;++j){
        for(int y=200;y<280;++y)for(int x=280;x<360;++x){
            auto v=c.textures[0][16*((y-200)/5)+(x-280)/5];for(int k=0;k<3;++k)v[k]=std::uint8_t(v[k]*ratios[j]);
            obs[y*640+x]=v;
        }
        auto cal=fit_oak(c,dirs[j],bg,obs);check(cal.pixels==5776&&cal.mae==Vector3{}&&cal.gain==Vector3{ratios[j],ratios[j],ratios[j]},"isolated directional control");
        gains[dirs[j]]=cal.gain;
    }
    reject([&]{fit_oak(c,1,bg,obs);});
    auto bad=obs;bad[0]={4,5,6};reject([&]{fit_oak(c,4,bg,bad);});
    bad=obs;for(int y=202;y<278;++y)for(int x=282;x<358;++x)if((x+y)%2)bad[y*640+x]={250,250,250};
    reject([&]{fit_oak(c,4,bg,bad);});
    // An independently generated centered oak photograph: 5x5 pixels per texel.
    for(int y=200;y<280;++y)for(int x=280;x<360;++x){auto tex=c.textures[0][(y-200)/5*16+(x-280)/5];for(int k=0;k<3;++k)obs[y*640+x][k]=tex[k]/2;}
    Camera cam(south());std::array<CellPos,1> pos{{{0,81,0}}};auto geom=geometry(cam,pos);
    for(auto method:{Sampler::nearest,Sampler::footprint}){
        auto layers=project_layers(cam,geom,c,gains,method);
        auto f=compile_image(cam.spec.window,layers,bg,obs);auto r=search(f.problem(),{all_states});
        check(r.certified&&r.best_cost==0&&r.supported_masks==Box{2},"calibration through certified search");
    }
    auto invalid=gains;invalid[0]=Vector3{1,0,1};
    reject([&]{project_layers(cam,geom,c,invalid,Sampler::nearest);});
    std::vector<unsigned char> rgba;rgba.reserve(640*480*4);for(auto v:bg)rgba.insert(rgba.end(),{v[0],v[1],v[2],255});
    lodepng::State png;png.encoder.auto_convert=0;
    std::vector<unsigned char> encoded;check(lodepng::encode(encoded,rgba,640,480,png)==0 && decode_frame(encoded)==bg,"PNG buffer decode");
    rgba[3]=1;encoded.clear();check(lodepng::encode(encoded,rgba,640,480,png)==0,"encode fixture");
    reject([&]{decode_frame(encoded);});
}
}
int main(){
    try{boundaries();controls_and_solve();std::cout<<"Camera boundaries, exclusions, independent directional oak fits, both samplers and PNG-buffer-to-proof checks passed.\n";}
    catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
