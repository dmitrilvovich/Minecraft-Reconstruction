#pragma once
#include "mcr/house/pipeline.hpp"
#include "native_json.hpp"
#include <filesystem>

namespace mcr::house::host {
namespace fs=std::filesystem;
using J=picojson::value;using O=picojson::object;using A=picojson::array;
inline J num(std::size_t n){return J(std::int64_t(n));}
template<class Range> J array(const Range& x){A a;for(auto& v:x){
    if constexpr(std::is_integral_v<std::decay_t<decltype(v)>>)a.emplace_back(std::int64_t(v));
    else a.emplace_back(v);
}return J(a);}
inline std::string text(const J& j){return j.serialize()+"\n";}
inline void need(bool p,const char* why){if(!p)throw std::runtime_error(why);}
Bytes read(const fs::path&,std::size_t limit=capture_limit);
std::string source(const fs::path&);
void write(const fs::path&,ByteView);
void save(const fs::path&,const J&);
std::string seal(const fs::path& tree,const fs::path& external);
O verify(const fs::path& tree,const fs::path& external,std::string_view digest);
struct Selected {
    Reconstruction rec;
    std::string key,target,profile,sampler,result_sha,trace_sha,original_file;
};
inline std::string result_identity(const std::string& board,const std::string& ledger,const std::string& key,
                                   const std::string& input,const std::string& objective,const std::string& config){
    return sha(board+"\n"+ledger+"\n"+key+"\n"+input+"\n"+objective+(config.empty()?"":"\n"+config));
}
void export_pack(const fs::path& root,const std::vector<Selected>& selected,const O& inventory,
                 const std::string& seal_id,const std::string& board_hash,const std::string& ledger_hash,bool general=false);
}
