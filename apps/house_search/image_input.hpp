#pragma once
#include "mcr/house/image_factors.hpp"
#include <filesystem>

namespace mcr::house::cli {
ImageFactors compile_files(const std::filesystem::path& layers,const std::filesystem::path& background,
                           const std::filesystem::path& target);
void write_factors(std::ostream&,const ImageFactors&);
void dump_factors(const ImageFactors&,const std::filesystem::path& factors,const std::filesystem::path& crop_mask);
}
