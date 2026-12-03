#include "host.hpp"
#include <fstream>
#include <iostream>
using namespace mcr::house;using namespace mcr::house::host;
template<class F> void rejects(F f){try{f();}catch(const std::exception&){return;}throw std::runtime_error("corrupt evidence accepted");}
int main(int argc,char** argv){try{
    need(argc==2,"test scratch directory");fs::path r=argv[1];
    fs::create_directories(r);
    auto tree=r/"tree",external=r/"tree.seal";fs::create_directory(tree);
    write(tree/"a",bytes_of("new prediction"));write(tree/"z/b",bytes_of("new trace"));
    rejects([&]{seal(tree,tree/"inside");});
    auto digest=seal(tree,external);need(verify(tree,external,digest).size()==2,"missing inventory");
    rejects([&]{verify(tree,external,std::string(64,'0'));});
    rejects([&]{seal(tree,external);}); // cannot replace a completed seal
    auto unlock=[](const fs::path& p){fs::permissions(p,fs::perms::owner_write,fs::perm_options::add);};
    unlock(tree);write(tree/"extra",bytes_of("unlisted"));rejects([&]{verify(tree,external,digest);});fs::remove(tree/"extra");
    unlock(tree/"a");std::ofstream(tree/"a")<<"changed";rejects([&]{verify(tree,external,digest);});
    std::ofstream(tree/"a")<<"new prediction";need(verify(tree,external,digest).size()==2,"restored test bytes");
    auto key=std::string("four/footprint/a");auto dir=tree/key;fs::create_directories(dir);
    auto files=r/"prediction";fs::rename(tree,files);
    std::vector<CellPos> cells{{0,0,0}};Ledger l{};Box d{all_states};auto rec=Reconstruction::solve(Problem(1,0,{}),d,{},cells,l,"live");
    auto rs=bytes_of("{\"all\":{}}"),ts=bytes_of("{\"all\":[]}");
    write(files/key/"results.json",rs);write(files/key/"traces.json",ts);
    O fake{{key+"/results.json",J(sha(rs))},{key+"/traces.json",J(sha(ts))}};
    rejects([&]{export_pack(r/"exports",{{rec,key,"a","four","footprint",sha(rs),sha(ts)}},fake,digest,"board","ledger");});
    need(!fs::exists(r/"exports"),"mismatched result must not produce templates");
    for(auto& e:fs::recursive_directory_iterator(r))unlock(e.path());fs::remove_all(r);
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
