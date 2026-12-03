#include "run_io.hpp"

#include "format.hpp"
#include <charconv>
#include <climits>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <locale>
#include <stdexcept>
#include <string_view>

namespace {
using namespace mcr::house;
template<typename T> T token(std::istream& in) {
    T x{};
    if (!(in>>x)) throw std::runtime_error("invalid or truncated input");
    return x;
}
std::ifstream input(const std::filesystem::path& path) {
    std::ifstream in(path);
    if (!in) throw std::runtime_error("cannot read "+path.string());
    in.imbue(std::locale::classic()); return in;
}
void end_of_input(std::istream& in) {
    std::string extra;
    if (in>>extra || !in.eof()) throw std::runtime_error("trailing input");
}
Box read_domains(const char* arg,int n) {
    if (std::string_view(arg)=="-") return Box(n,all_states);
    auto in=input(arg); Box d;
    for (int i=0;i<n;++i) d.push_back(token<int>(in));
    end_of_input(in); return d;
}
template<typename T> T argument(std::string_view s) {
    T x{}; auto [end,ec]=std::from_chars(s.data(),s.data()+s.size(),x);
    if (ec!=std::errc{} || end!=s.data()+s.size()) throw std::invalid_argument("invalid numeric budget");
    return x;
}
}
namespace mcr::house::cli {
void new_pair(const std::filesystem::path& first_out,const std::filesystem::path& second_out){
    namespace fs=std::filesystem;
    if (fs::exists(first_out) || fs::exists(second_out) ||
            fs::weakly_canonical(fs::absolute(first_out))==fs::weakly_canonical(fs::absolute(second_out)))
            throw std::runtime_error("choose two separate, new output files");
}
void solve_files(const Problem& problem,int argc,char** tail){
    if(argc!=3 && argc!=5)throw std::invalid_argument("invalid solve arguments");
    const auto first_out=tail[1],second_out=tail[2];new_pair(first_out,second_out);
    auto d=read_domains(tail[0],problem.cells());Budget budget;
    if(argc==5){budget.nodes=argument<std::uint64_t>(tail[3]);budget.seconds=argument<double>(tail[4]);
        if(budget.nodes>std::uint64_t(INT64_MAX))throw std::invalid_argument("node budget outside the JSON integer range");}
    auto r=search(problem,d,budget);
    std::ofstream trace(second_out); trace.exceptions(std::ios::badbit|std::ios::failbit); trace<<format::trace_text(r)<<'\n'; trace.close();
    std::ofstream out(first_out); out.exceptions(std::ios::badbit|std::ios::failbit); out<<format::result_text(r)<<'\n'; out.close();
    std::cout<<(r.certified?"CERTIFIED":"UNRESOLVED")<<" upper="<<r.best_cost<<" lower="<<r.global_lower<<" nodes="<<r.trace.size()<<'\n';
}
}
