#include "mcr/house/pipeline.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <stdexcept>

namespace mcr::house {
namespace {
void require(bool ok,const char* why){if(!ok)throw std::invalid_argument(why);}
std::size_t viewport(const ImageWindow& w,std::size_t p){
    return (p/w.crop_width+w.y)*w.width+p%w.crop_width+w.x;
}
constexpr int offsets[]{0,1,2,3,4,5,6,7,11,12,13,14,15,16};
}
Bytes eligibility(const ImageWindow& w,std::span<const ProjectedCell> layers,ByteView selection){
    Bytes mask(w.pixel_count(),1);
    if(!selection.empty()){require(selection.size()==mask.size(),"selection dimensions");
        for(std::size_t i=0;i<mask.size();++i)mask[i]=selection[i]!=0;}
    std::size_t area=std::size_t(w.crop_width)*w.crop_height;
    for(const auto& c:layers){require(c.eligible.size()==area,"layer mask dimensions");
        for(std::size_t p=0;p<area;++p)if(!c.eligible[p])mask[viewport(w,p)]=0;}
    return mask;
}
Raster draw(const ImageWindow& w,std::span<const CellGeometry> geo,std::span<const ProjectedCell> layers,
            ByteView mask,std::span<const int> scene,std::span<const int> variant,
            std::span<const Rgb8> plate,std::span<const Rgb8> obs){
    auto n=w.pixel_count();require(plate.size()==n&&mask.size()==n&&(obs.empty()||obs.size()==n),"frame dimensions");
    require(scene.size()==layers.size()&&variant.size()==scene.size()&&geo.size()==scene.size()&&scene.size()<UINT32_MAX,"owner map dimensions");
    Raster out;out.prediction.assign(plate.begin(),plate.end());out.owner.resize(n);out.face.resize(n);
    if(!obs.empty())out.error.resize(n);
    std::vector<double> depth(std::size_t(w.crop_width)*w.crop_height,std::numeric_limits<double>::infinity());
    for(std::size_t i=0;i<scene.size();++i){
        int s=scene[i],v=variant[i];require(s>=0&&s<states&&v>=0&&v<offsets[s+1]-offsets[s],"invalid witness state/variant");if(!s)continue;
        int k=(s-1)%3;const auto& layer=layers[i].samples;
        require(layer.size()==geo[i].pixels.size(),"geometry/layer mismatch");
        for(std::size_t j=0;j<layer.size();++j){auto& q=layer[j];auto p=q.pixel;
            require(p<depth.size()&&p==geo[i].pixels[j].pixel,"candidate pixel mismatch");
            auto idx=viewport(w,p);if(!mask[idx]||!(q.depth[k]<depth[p]))continue;
            depth[p]=q.depth[k];auto f=geo[i].pixels[j].shapes[k].face;require(f>=0&&f<6,"invalid hit face");
            out.owner[idx]=std::uint32_t(i+1);out.face[idx]=std::uint8_t(f+1);out.prediction[idx]=q.rgb[offsets[s]+v];}
    }
    for(std::size_t p=0;p<n;++p){
        if(!mask[p]){out.owner[p]=UINT32_MAX;out.face[p]=255;out.prediction[p]={};continue;}
        if(!obs.empty())for(int c=0;c<3;++c){auto d=std::abs(int(obs[p][c])-out.prediction[p][c]);
            out.error[p]=std::max(out.error[p],std::uint8_t(d));out.cost+=d<=8?d*d:16*d-64;}
    }
    return out;
}
Reconstruction Reconstruction::solve(const Problem& p,const Box& domain,Budget budget,std::span<const CellPos> cells,const Ledger& ledger,std::string id){
    require(!id.empty()&&std::size_t(p.cells())==cells.size(),"missing objective identity or cell ledger");
    Reconstruction o;o.identity_=std::move(id);o.cells_={cells.begin(),cells.end()};o.ledger_=ledger;
    o.result_=search(p,domain,budget);
    const auto& r=o.result_;auto [cost,vs]=p.exact(r.witness);
    require(cost==r.best_cost&&vs==r.variant,"joint witness rescore disagrees");
    return o;
}
} // namespace mcr::house
