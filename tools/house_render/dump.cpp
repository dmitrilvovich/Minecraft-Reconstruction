#include "dump.hpp"
#include <bit>
#include <fstream>
#include <stdexcept>
namespace mcr::house::cli {
namespace fs=std::filesystem;
std::vector<std::uint8_t> bytes(const fs::path& p) {
    std::ifstream in(p,std::ios::binary);if(!in)throw std::runtime_error("cannot read "+p.string());
    auto n=fs::file_size(p);if(n>128*1024*1024)throw std::invalid_argument("oversized input");
    std::vector<std::uint8_t> b(n);in.read(reinterpret_cast<char*>(b.data()),std::streamsize(n));
    if(!in) throw std::runtime_error("short read");
    return b;
}
std::string source(const fs::path& p){auto b=bytes(p);return {b.begin(),b.end()};}
namespace {
struct Writer {
    std::ofstream f;
    explicit Writer(const fs::path& p) {
        if(fs::exists(p))throw std::runtime_error("output already exists: "+p.string());
        f.exceptions(std::ios::badbit|std::ios::failbit);f.open(p,std::ios::binary);
    }
    void raw(const void* p,std::size_t n){f.write(static_cast<const char*>(p),std::streamsize(n));}
    void word(std::uint64_t k,int n){for(int i=0;i<n;++i){f.put(static_cast<char>(k&255));k>>=8;}}
    void real(double v){static_assert(std::numeric_limits<double>::is_iec559 && sizeof(double)==8);word(std::bit_cast<std::uint64_t>(v),8);}
};
}
void dump_geometry(std::span<const CellGeometry> geo,const fs::path& p){
    Writer out(p);out.raw("MCRGEO1\n",8);out.word(geo.size(),4);
    for(const auto& c:geo){out.word(c.pixels.size(),4);for(const auto& q:c.pixels){out.word(q.pixel,4);
        for(const auto& h:q.shapes){out.real(h.entry);out.real(h.exit);out.word(std::uint8_t(h.face),1);out.word(h.flags,1);}
        out.word(q.reason({true,false,true,false,false,true}),1);out.word(q.reason({true,false,true,false,true,true}),1);}}
    out.f.close();
}
void dump_layers(ImageWindow w,std::span<const ProjectedCell> cells,const fs::path& p) {
    Writer out(p);out.raw("MCRLAY1\n",8);
    for(auto k:{w.width,w.height,w.x,w.y,w.crop_width,w.crop_height})out.word(k,4);
    out.word(cells.size(),4);
    for(const auto& c:cells){for(std::size_t i=0;i<c.eligible.size();i+=8){int v=0;
        for(std::size_t j=0;j<8 && i+j<c.eligible.size();++j)v|=(c.eligible[i+j]!=0)<<j;
        out.word(v,1);}
        out.word(c.samples.size(),4);
        for(const auto& s:c.samples){out.word(s.pixel,4);out.real(s.near_depth);out.real(s.far_depth);
            for(auto d:s.depth)out.real(d);
            for(auto t:s.rgb)out.raw(t.data(),3);}
    }
    out.f.close();
}
}
