#include "image_input.hpp"
#include <bit>
#include <fstream>
#include <limits>
#include <locale>
#include <stdexcept>
#include <string_view>

namespace mcr::house::cli {
namespace {
using Path=std::filesystem::path;
struct Binary {
    std::ifstream stream;
    std::uintmax_t left;
    explicit Binary(const Path& p) : stream(p,std::ios::binary),left(std::filesystem::file_size(p)) {
        if (!stream) throw std::runtime_error("cannot open "+p.string());
        stream.exceptions(std::ios::badbit|std::ios::failbit);
    }
    void read(void* dest,std::size_t n) {
        if (n>left || n>std::uintmax_t(std::numeric_limits<std::streamsize>::max()))
            throw std::runtime_error("truncated or oversized binary input");
        stream.read(static_cast<char*>(dest),static_cast<std::streamsize>(n)); left-=n;
    }
};
std::uint32_t u32(const std::uint8_t* p) {
    std::uint32_t n=0; for (int j=3;j>=0;--j) n=(n<<8)|p[j]; return n;
}
std::uint32_t u32(Binary& in) {std::array<std::uint8_t,4> a;in.read(a.data(),a.size());return u32(a.data());}
double f64(const std::uint8_t* p) {
    static_assert(sizeof(double)==8 && std::numeric_limits<double>::is_iec559);
    std::uint64_t n=0; for (int j=7;j>=0;--j) n=(n<<8)|p[j]; return std::bit_cast<double>(n);
}
std::vector<Rgb8> image(const Path& p,std::size_t n) {
    Binary src(p);
    static_assert(sizeof(Rgb8)==3);
    if (src.left!=std::uint64_t(n)*3 || n>std::numeric_limits<std::size_t>::max()/3)
        throw std::runtime_error("wrong RGB8 frame size");
    std::vector<Rgb8> rgb(n);src.read(rgb.data(),n*3);return rgb;
}
} // namespace

ImageFactors compile_files(const Path& path,const Path& plate,const Path& observed) {
    Binary src(path);
    std::array<char,8> magic;src.read(magic.data(),magic.size());
    if (std::string_view(magic.data(),magic.size())!="MCRLAY1\n") throw std::runtime_error("expected MCRLAY1 layers");
    ImageWindow w{u32(src),u32(src),u32(src),u32(src),u32(src),u32(src)};
    auto n=u32(src);const auto area=w.pixel_count(), crop=std::size_t(w.crop_width)*w.crop_height;
    const auto mask_bytes=crop/8+(crop%8!=0);
    if (!n || n>std::uint32_t(std::numeric_limits<int>::max()/states) || n>src.left/(mask_bytes+4ull))
        throw std::runtime_error("invalid layer count");
    std::vector<ProjectedCell> cells(n);
    std::vector<std::uint8_t> packed(mask_bytes);
    for (auto& cell:cells) {
        src.read(packed.data(),packed.size()); cell.eligible.resize(crop);
        for (std::size_t i=0;i<crop;++i) cell.eligible[i]=(packed[i/8]>>(i%8))&1;
        auto count=u32(src);
        std::array<std::uint8_t,92> row;
        if (count>crop || count>src.left/row.size()) throw std::runtime_error("invalid layer sample count");
        cell.samples.resize(count);
        for (auto& s:cell.samples) {
            src.read(row.data(),row.size());
            s.pixel=u32(row.data());s.near_depth=f64(row.data()+4);s.far_depth=f64(row.data()+12);
            for (std::size_t k=0;k<3;++k) s.depth[k]=f64(row.data()+20+k*8);
            for (std::size_t v=0;v<variants;++v) for (std::size_t k=0;k<3;++k) s.rgb[v][k]=row[44+3*v+k];
        }
    }
    if (src.left) throw std::runtime_error("trailing layer bytes");
    const auto bg=image(plate,area),target=image(observed,area);
    return compile_image(w,cells,bg,target);
}
void write_factors(std::ostream& out,const ImageFactors& f) {
    out<<"MCRF1 "<<f.cells<<' '<<f.groups.size()<<' '<<f.constant<<'\n';
    for (const auto& g:f.groups) {
        out<<g.background<<' '<<g.front_to_back.size()<<'\n';
        for (const auto& e:g.front_to_back) {
            out<<e.cell<<' '<<e.hit_mask;
            for (auto v:e.cost) out<<' '<<v;
            out<<'\n';
        }
    }
}
void dump_factors(const ImageFactors& f,const Path& path,const Path& mask) {
    std::ofstream out(path,std::ios::binary);out.exceptions(std::ios::failbit|std::ios::badbit);out.imbue(std::locale::classic());
    write_factors(out,f);
    out.close();
    std::ofstream m(mask,std::ios::binary);m.exceptions(std::ios::failbit|std::ios::badbit);
    m.write(reinterpret_cast<const char*>(f.crop_eligible.data()),static_cast<std::streamsize>(f.crop_eligible.size()));m.close();
}
} // namespace mcr::house::cli
