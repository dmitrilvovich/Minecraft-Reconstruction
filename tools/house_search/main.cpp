#include "image_input.hpp"

#include "run_io.hpp"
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
Problem read_problem(const std::filesystem::path& path) {
    auto in=input(path);
    if (token<std::string>(in)!="MCRF1") throw std::runtime_error("expected MCRF1 factors");
    const int n=token<int>(in), g=token<int>(in);
    const Score constant=token<Score>(in);
    if (n<1 || n>INT_MAX/states || g<0 || g>=INT_MAX) throw std::runtime_error("invalid factor dimensions");
    std::vector<Group> groups;
    for (int j=0;j<g;++j) {
        Group group{token<Score>(in),{}};
        const int k=token<int>(in);
        if (k<0 || k>n) throw std::runtime_error("invalid group size");
        for (int e=0;e<k;++e) {
            Edge edge{token<int>(in),token<int>(in),{}};
            for (auto& cost : edge.cost) cost=token<Score>(in);
            group.front_to_back.push_back(edge);
        }
        groups.push_back(std::move(group));
    }
    end_of_input(in); return Problem(n,constant,groups);
}
} // namespace
int main(int argc,char** argv) {
    const auto mode=argc>1?std::string_view(argv[1]):std::string_view{};
    const bool dump=mode=="--dump-factors",image=mode=="--image";
    const int shift=image?3:0;
    if (dump ? argc!=7 : (argc!=5+shift && argc!=7+shift)) {
        std::cerr<<"Usage: mcr_house_search FACTORS DOMAINS|- NEW_RESULT NEW_TRACE [MAX_NODES SECONDS]\n"
                   "       mcr_house_search --image LAYERS BG.rgb TARGET.rgb DOMAINS|- NEW_RESULT NEW_TRACE [MAX_NODES SECONDS]\n"
                   "       mcr_house_search --dump-factors LAYERS BG.rgb TARGET.rgb NEW_FACTORS NEW_CROP_MASK\n";
        return 2;
    }
    try {
        if (dump) {
            const auto first_out=argv[5],second_out=argv[6];cli::new_pair(first_out,second_out);
            auto factors=cli::compile_files(argv[2],argv[3],argv[4]);
            cli::dump_factors(factors,first_out,second_out);
            std::cout<<"groups="<<factors.groups.size()<<" active_pixels="<<factors.active_pixels<<" constant="<<factors.constant<<'\n';
            return 0;
        }
        // The image path constructs the Problem in memory. It never reads or writes an MCRF1 file.
        auto f=image?cli::compile_files(argv[2],argv[3],argv[4]).problem():read_problem(argv[1]);
        cli::solve_files(f,argc-(2+shift),argv+2+shift);
    } catch (const std::exception& e) { std::cerr<<"house search: "<<e.what()<<'\n'; return 1; }
}
