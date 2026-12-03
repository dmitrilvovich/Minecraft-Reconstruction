#pragma once
#include "mcr/house/render.hpp"
#include <filesystem>
namespace mcr::house::cli {
std::vector<std::uint8_t> bytes(const std::filesystem::path&);
std::string source(const std::filesystem::path&);
void dump_geometry(std::span<const CellGeometry>,const std::filesystem::path&);
void dump_layers(ImageWindow,std::span<const ProjectedCell>,const std::filesystem::path&);
}
