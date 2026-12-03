#pragma once
#include "mcr/house/image_factors.hpp"
#include <iosfwd>

// Canonical evidence formats shared by the native host and the replay tools. No file access.
namespace mcr::house::format {
void write_factors(std::ostream&, const ImageFactors&);
std::string result_text(const Result&);
std::string trace_text(const Result&);
}
