#pragma once
#include "mcr/house/search.hpp"
#include <filesystem>
namespace mcr::house::cli {
void new_pair(const std::filesystem::path&,const std::filesystem::path&);
// tail: DOMAINS|- NEW_RESULT NEW_TRACE [MAX_NODES SECONDS]
void solve_files(const Problem&,int argc,char** tail);
}
