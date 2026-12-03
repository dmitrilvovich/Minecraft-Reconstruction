#include "mcr/house/render.hpp"
#include "render_math.hpp"
#include <algorithm>
#include <cmath>
#include <stdexcept>

extern "C" int mf_sample(int,int,const int*,const int*,const double*,const double*,const double*,const unsigned char*,double*);
namespace mcr::house {
namespace {
Matrix3 multiply(const Matrix3& a,const Matrix3& b){
    Matrix3 out{};for(int i=0;i<3;++i)for(int j=0;j<3;++j)
        for(int k=0;k<3;++k)out[i][j]+=a[i][k]*b[k][j];
    return out;
}
Matrix3 inverse(Matrix3 a){
    Matrix3 b{};for(int i=0;i<3;++i)b[i][i]=1;
    for(int j=0;j<3;++j){
        int pivot=j;for(int i=j+1;i<3;++i)if(std::abs(a[i][j])>std::abs(a[pivot][j]))pivot=i;
        if(!std::isfinite(a[pivot][j])||a[pivot][j]==0)throw std::invalid_argument("singular projected face");
        std::swap(a[j],a[pivot]);std::swap(b[j],b[pivot]);
        double den=a[j][j];for(int t=0;t<3;++t){a[j][t]/=den;b[j][t]/=den;}
        for(int i=0;i<3;++i)if(i!=j){double r=a[i][j];for(int t=0;t<3;++t){a[i][t]-=r*a[j][t];b[i][t]-=r*b[j][t];}}
    }
    return b;
}
std::array<double,9> flat(const Matrix3& m){
    std::array<double,9> a;for(int i=0;i<3;++i)std::copy_n(m[i].begin(),3,a.begin()+3*i);return a;
}
using detail::gained;
using Wide=std::int64_t;
std::array<Wide,16> weights(Wide edge,Wide step,Wide start,Wide end,Wide a,Wide b){
    Wide den=end-start;auto uv=[&](Wide x){return a*den+(std::clamp(x,start,end)-start)*(b-a);};
    auto l=uv(edge),r=uv(edge+step);if(l>r)std::swap(l,r);std::array<Wide,16> out;
    for(int i=0;i<16;++i)out[i]=std::max(Wide{0},std::min(r,(i+1)*den)-std::max(l,i*den));
    return out;
}
Rgb8 south_pixel(CellPos cell,Shape shape,int x,int y,const FaceRecipe& rec,const Texture16& tex,const Vector3& gain,Sampler sampler){
    // Original fronto-parallel integer screen stencil; normalize on the owning face and round once.
    Wide step=3LL-cell[2],xx=120-240LL*cell[0]+(x-320)*step,yy=120+240LL*(Wide(cell[1])-81)+(y-240)*step;
    Wide top=Wide(240*(1-heights[shape][1])),bot=Wide(240*(1-heights[shape][0]));
    Wide u=Wide(rec.uv[0][2]),v=Wide(rec.uv[1][2]),U=Wide(rec.uv[0][0]+rec.uv[0][1]+rec.uv[0][2]),V=Wide(rec.uv[1][0]+rec.uv[1][1]+rec.uv[1][2]);
    Vector3 raw;Rgb8 rgb;
    if(sampler==Sampler::nearest){
        Wide i=std::clamp<Wide>((u*480+(2*xx+step)*(U-u))/480,0,15);
        Wide j=std::clamp<Wide>((v*2*(bot-top)+(2*yy+step-2*top)*(V-v))/(2*(bot-top)),0,15);
        for(int k=0;k<3;++k)raw[k]=tex[j*16+i][k];
    }else{
        auto wx=weights(xx,step,0,240,u,U),wy=weights(yy,step,top,bot,v,V);
        std::array<Wide,3> sum{};Wide area=0;
        for(int j=0;j<16;++j)if(wy[j])for(int i=0;i<16;++i)if(wx[i]){
            auto a=wy[j]*wx[i];area+=a;for(int k=0;k<3;++k)sum[k]+=a*tex[16*j+i][k];
        }
        if(area<=0)throw std::invalid_argument("owned pixel has no face footprint");
        for(int k=0;k<3;++k)raw[k]=double(sum[k])/double(area);
    }
    for(int k=0;k<3;++k)rgb[k]=gained(raw[k],gain[k],false);
    return rgb;
}
struct Batch {std::vector<int> x,y;std::vector<std::size_t> index;};
} // namespace
std::vector<ProjectedCell> project_layers(const Camera& cam,std::span<const CellGeometry> geometry,
                                          const Catalog& catalog,const Gains& gains,Sampler method){
    if(method!=Sampler::nearest && method!=Sampler::footprint) throw std::invalid_argument("unknown sampler");
    Directions dirs{};for(int f=0;f<6;++f)if(gains[f]){
        for(double g:*gains[f])if(!(g>0 && g<3))throw std::invalid_argument("invalid directional gain");
        dirs[f]=true;
    }
    const auto& s=cam.spec;const auto& w=s.window;
    const bool south=s.eye==Vector3{.5,81.5,4}&&s.yaw==180&&s.pitch==0&&s.vertical_fov==90&&w.x==192&&w.y==112;
    std::vector<ProjectedCell> layers;layers.reserve(geometry.size());
    for(const auto& c:geometry){
        auto& layer=layers.emplace_back();layer.eligible.assign(w.crop_width*w.crop_height,1);layer.samples.resize(c.pixels.size());
        std::array<std::array<Batch,6>,3> batches;
        for(std::size_t i=0;i<c.pixels.size();++i){
            const auto& p=c.pixels[i];
            if(p.pixel>=layer.eligible.size() || (i && p.pixel<=c.pixels[i-1].pixel))
                throw std::invalid_argument("unordered or out-of-crop geometry");
            for(const auto& h:p.shapes) if(h.face < -1 || h.face >= 6) throw std::invalid_argument("invalid face");
            auto& sample=layer.samples[i];sample.pixel=p.pixel;
            sample.near_depth=p.shapes[cube].entry;sample.far_depth=p.shapes[cube].exit;
            const bool safe=!p.reason(dirs);layer.eligible[p.pixel]=safe;
            for(int sh=0;sh<3;++sh){auto& h=p.shapes[sh];sample.depth[sh]=h.entry;
                if(safe && h.face>=0){auto& b=batches[sh][h.face];b.x.push_back(int(w.x+p.pixel%w.crop_width));b.y.push_back(int(w.y+p.pixel/w.crop_width));b.index.push_back(i);}}
        }
        for(int column=1;column<variants;++column){
            const auto& model=catalog.model[column];
            if(model.shape<cube || model.shape>top_slab)throw std::invalid_argument("invalid model shape");
            for(int f=0;f<6;++f){
                const auto& b=batches[model.shape][f];if(b.index.empty())continue;
                const auto& rec=model.faces[f];const auto& tex=catalog.textures.at(rec.texture);const auto& gain=*gains[f];
                if(f==0 && south){
                    for(std::size_t i=0;i<b.index.size();++i)layer.samples[b.index[i]].rgb[column]=
                        south_pixel(c.pos,model.shape,b.x[i],b.y[i],rec,tex,gain,method);
                    continue;
                }
                auto frame=detail::frame(f,model.shape);Matrix3 plane;
                for(int j=0;j<3;++j)plane[j]={frame.u[j],frame.v[j],double(c.pos[j])+frame.origin[j]-s.eye[j]};
                const auto h=multiply(multiply(cam.matrix,plane),inverse(rec.uv));
                const auto m=flat(h),inv=flat(inverse(h));
                std::vector<double> raw(3*b.index.size());
                if(mf_sample(method==Sampler::footprint,int(b.index.size()),b.x.data(),b.y.data(),m.data(),inv.data(),rec.rect.data(),
                             reinterpret_cast<const unsigned char*>(&tex),raw.data()))
                    throw std::invalid_argument("invalid projected footprint");
                for(std::size_t i=0;i<b.index.size();++i)for(int k=0;k<3;++k)
                    layer.samples[b.index[i]].rgb[column][k]=gained(raw[3*i+k],gain[k],true);
            }
        }
    }
    return layers;
}
} // namespace mcr::house
