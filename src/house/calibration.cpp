#include "mcr/house/render.hpp"
#include "render_math.hpp"
#include <stdexcept>
namespace mcr::house {
Calibration fit_oak(const Catalog& cat,int f,std::span<const Rgb8> bg,std::span<const Rgb8> obs) {
    // Published isolated controls. A target frame or another direction cannot enter this fit.
    CameraSpec s{{},180,0,90,{640,480,192,112,256,256}};
    switch(f){
        case 0:s.eye={.5,81.5,4};break;
        case 2:s.eye={4,81.5,.5};s.yaw=90;break;
        case 5:s.eye={.5,78,.5};s.pitch=-90;break;
        case 4:s.eye={.5,85,.5};s.pitch=90;break;
        default:throw std::invalid_argument("no genuine oak control for this direction");
    }
    if(bg.size()!=640*480 || obs.size()!=bg.size())throw std::invalid_argument("control frame dimensions");
    Camera cam(s);const std::array<CellPos,1> pos{{{0,81,0}}};
    auto geo=geometry(cam,pos);Gains unit;unit[f]=Vector3{1,1,1};
    auto layers=project_layers(cam,geo,cat,unit,Sampler::nearest);
    const auto& layer=layers.front();
    std::vector<Rgb8> reference(640*480);std::vector<std::uint8_t> silhouette(reference.size());
    for(std::size_t i=0;i<layer.samples.size();++i){
        const auto& sample=layer.samples[i];
        if(!layer.eligible[sample.pixel])continue;
        if(geo[0].pixels[i].shapes[cube].face!=f)throw std::invalid_argument("calibration face orientation");
        auto p=(112+sample.pixel/256)*640+192+sample.pixel%256;
        reference[p]=sample.rgb[1];silhouette[p]=1;
    }
    std::array<std::uint64_t,3> xy{},xx{},abs_error{};std::uint64_t squared=0,blank_squared=0;
    for(int y=0;y<480;++y)for(int x=0;x<640;++x){
        auto i=y*640+x;bool want=x>=280 && x<360 && y>=200 && y<280;
        if(bool(silhouette[i])!=want)throw std::invalid_argument("calibration geometry");
        if((bg[i]!=obs[i])!=want)throw std::invalid_argument("calibration silhouette mismatch");
        if(x<282||x>=358||y<202||y>=278)continue;
        for(int k=0;k<3;++k){unsigned a=reference[i][k],b=obs[i][k];xy[k]+=a*b;xx[k]+=a*a;}
    }
    Calibration out{{},{},76*76};
    for(int k=0;k<3;++k){
        if(!xx[k])throw std::invalid_argument("empty calibration channel");
        out.gain[k]=double(xy[k])/double(xx[k]);
        if(!(out.gain[k]>0&&out.gain[k]<3))throw std::invalid_argument("invalid calibration gain");
    }
    for(int y=202;y<278;++y)for(int x=282;x<358;++x)for(int k=0;k<3;++k){
        auto p=y*640+x;int d=int(detail::gained(reference[p][k],out.gain[k],false))-obs[p][k],e=int(bg[p][k])-obs[p][k];
        abs_error[k]+=std::abs(d);squared+=d*d;blank_squared+=e*e;
    }
    for(int k=0;k<3;++k){
        out.mae[k]=double(abs_error[k])/out.pixels;
        if(out.mae[k]>1)throw std::invalid_argument("unsupported calibration appearance");
    }
    if(squared>=blank_squared)throw std::invalid_argument("oak fit does not improve on background");
    return out;
}
}
