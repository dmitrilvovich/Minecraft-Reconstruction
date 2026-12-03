#include "host.hpp"
#include <fstream>

namespace mcr::house::host {
Bytes read(const fs::path& p,std::size_t limit){
    auto n=fs::file_size(p);need(n<=limit,"input exceeds size limit");Bytes b(static_cast<std::size_t>(n));
    std::ifstream f(p,std::ios::binary);f.exceptions(std::ios::failbit|std::ios::badbit);
    if(n)f.read(reinterpret_cast<char*>(b.data()),std::streamsize(n));
    need(f.peek()==std::char_traits<char>::eof(),"file length changed");return b;
}
std::string source(const fs::path& p){auto b=read(p,member_limit);return {b.begin(),b.end()};}
void write(const fs::path& p,ByteView bytes){
    fs::create_directories(p.parent_path());
    std::ofstream out(p,std::ios::binary|std::ios::noreplace);out.exceptions(std::ios::badbit|std::ios::failbit);
    if(!bytes.empty())out.write(reinterpret_cast<const char*>(bytes.data()),std::streamsize(bytes.size()));out.close();
}
void save(const fs::path& p,const J& j){write(p,bytes_of(text(j)));}
namespace {
O inventory(const fs::path& root){
    need(fs::is_directory(fs::symlink_status(root)),"seal root must be a directory, not a link");O obj;
    for(const auto& e:fs::recursive_directory_iterator(root)){
        auto st=e.symlink_status();if(fs::is_directory(st))continue;
        need(fs::is_regular_file(st),"non-regular entry in evidence tree");
        obj[e.path().lexically_relative(root).generic_string()]=J(sha(read(e.path())));
    }
    return obj;
}
void outside(const fs::path& tree,const fs::path& path){
    auto rel=fs::weakly_canonical(path).lexically_relative(fs::canonical(tree));
    need(rel.empty()||*rel.begin()=="..","external seal must be outside the prediction tree");
}
void lock(const fs::path& p){using P=fs::perms;fs::permissions(p,P::owner_write|P::group_write|P::others_write,fs::perm_options::remove);}
}
std::string seal(const fs::path& tree,const fs::path& path){
    outside(tree,path);auto contents=bytes_of(text(J(inventory(tree))));write(path,contents);
    for(auto& e:fs::recursive_directory_iterator(tree))lock(e.path());
    lock(tree);lock(path);return sha(contents);
}
O verify(const fs::path& tree,const fs::path& path,std::string_view digest){
    outside(tree,path);need(fs::is_regular_file(fs::symlink_status(path)),"seal is not a regular file");
    auto raw=source(path);need(sha(raw)==digest,"external seal identity mismatch");
    auto got=inventory(tree);need(detail::json(raw)==J(got),"sealed evidence inventory mismatch");return got;
}
}
