#pragma once
#include "mcr/house/image_factors.hpp"
#include <limits>
#include <map>
#include <string_view>

namespace mcr::house {
using Vector3 = std::array<double,3>;
using CellPos = std::array<int,3>;
using Matrix3 = std::array<Vector3,3>;
inline constexpr std::array<std::string_view,6> face_names{"south","north","east","west","up","down"};
enum Shape : int { cube, bottom_slab, top_slab };
inline constexpr std::array<std::array<double,2>,3> heights{{{0,1},{0,.5},{.5,1}}};
using Directions = std::array<bool,6>;
using Gains = std::array<std::optional<Vector3>,6>;
enum class Sampler { nearest, footprint };
struct CameraSpec {
    Vector3 eye{};
    double yaw{}, pitch{}, vertical_fov{};
    ImageWindow window{};
};
struct Board { CameraSpec camera; std::vector<CellPos> cells; };
struct Intersection {
    double entry=std::numeric_limits<double>::infinity(), exit=-std::numeric_limits<double>::infinity();
    std::int8_t face=-1;
    std::uint8_t flags=0; // 1 tangent, 2 footprint crosses the horizon
};
struct GeometryPixel {
    std::uint32_t pixel;
    std::array<Intersection,3> shapes;
    std::uint8_t reason(const Directions&) const; // also includes bit 4 for uncalibrated faces
};
struct CellGeometry {CellPos pos; std::vector<GeometryPixel> pixels;};
struct Camera {
    enum class Coverage { enclosed, clipped };
    explicit Camera(CameraSpec, Coverage = Coverage::enclosed);
    Coverage coverage;
    CameraSpec spec;
    Vector3 forward,right,down,horizon;
    double focal;
    Matrix3 matrix; // world offset -> homogeneous absolute screen position
    Vector3 ray(int absolute_x,int absolute_y) const;
    Intersection intersect(const Vector3& ray,const CellPos&,Shape) const;
    CellGeometry project(const CellPos&) const;
};
std::vector<CellGeometry> geometry(const Camera&,std::span<const CellPos>);

struct FaceRecipe {Matrix3 uv; std::array<double,4> rect; std::size_t texture;};
struct ModelVariant {Shape shape; std::array<FaceRecipe,6> faces;};
using Texture16 = std::array<Rgb8,256>;
struct Catalog {
    std::array<std::string,states> names;
    std::array<ModelVariant,variants> model{}; // column zero is air; never sampled
    std::vector<Texture16> textures;
};
using AssetBytes=std::map<std::string,std::vector<std::uint8_t>>;
Catalog prepare_catalog(std::string_view lock_json,const AssetBytes&);
std::vector<std::string> locked_asset_names(std::string_view lock_json);
std::vector<Rgb8> decode_frame(std::span<const std::uint8_t> png,unsigned width=640,unsigned height=480); // opaque RGB(A)8, not a capture-provenance check
// Geometry must come from this camera. Eligibility is local to each candidate here;
// Stage 2 intersects those masks before the image objective is built.
std::vector<ProjectedCell> project_layers(const Camera&,std::span<const CellGeometry>,
                                          const Catalog&,const Gains&,Sampler);
struct Calibration {Vector3 gain,mae; std::size_t pixels;};
Calibration fit_oak(const Catalog&,int direction,std::span<const Rgb8> empty,std::span<const Rgb8> oak);
Board read_board(std::string_view json);
} // namespace mcr::house
