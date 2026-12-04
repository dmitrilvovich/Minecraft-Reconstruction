#pragma once
#include "mcr/house/render.hpp"
#include <set>

namespace mcr::house {
using Bytes = std::vector<std::uint8_t>;
using ByteView = std::span<const std::uint8_t>;
using Files = std::map<std::string,Bytes>;
using Ledger = std::array<std::string,states>;
std::string sha(ByteView);
std::string sha(std::string_view);
Bytes bytes_of(std::string_view);
inline constexpr std::size_t max_frame_pixels=1u<<24;
inline constexpr std::size_t member_limit=16u<<20, capture_limit=16*member_limit+(1u<<20);
struct Capture {
    Files originals;
    std::map<std::string,std::vector<Rgb8>> frames;
    std::map<std::string,std::string> hashes;
};
struct OakPair { std::string empty, oak; };
struct CaptureRoles {
    std::string background, target;
    std::optional<std::string> background_repeat, target_repeat;
    std::array<std::optional<OakPair>,6> controls;
};
struct SingleImageConfig {
    Board board;
    CaptureRoles roles;
    Sampler sampler{};
    Budget budget;
    std::string asset_lock;
    std::vector<std::array<unsigned,4>> excluded_rectangles; // absolute x,y,width,height
};
SingleImageConfig read_single_config(std::string_view);
Bytes scoring_region(const SingleImageConfig&); // computed without loading any image
Capture intake_single(ByteView archive,const CaptureRoles&,unsigned width,unsigned height);
Capture intake(ByteView archive, std::string_view declared_departure={});
std::vector<Rgb8> capture_png(ByteView,unsigned width=640,unsigned height=480);
Bytes png(ByteView pixels,unsigned width,unsigned height,bool rgb);
Bytes stored_zip(const Files&); // deterministic passive pack, no filesystem
Bytes gzip(ByteView);
struct Raster {
    std::vector<Rgb8> prediction;
    std::vector<std::uint32_t> owner; // ledger index + 1, zero background, UINT32_MAX excluded
    Bytes face, error;
    Score cost{};
};
Bytes eligibility(const ImageWindow&,std::span<const ProjectedCell>, ByteView selection={});
Raster draw(const ImageWindow&,std::span<const CellGeometry>,std::span<const ProjectedCell>,
            ByteView mask,std::span<const int> scene,std::span<const int> variants,
            std::span<const Rgb8> plate,std::span<const Rgb8> observation={});

// These coordinates and state names travel with the objective. No external result import.
class Reconstruction {
public:
    static Reconstruction solve(const Problem&,const Box&,Budget,std::span<const CellPos>,const Ledger&,
                                std::string identity);
    const Result& result() const {return result_;}
    const std::string& identity() const {return identity_;}
    const std::vector<CellPos>& cells() const {return cells_;}
    const Ledger& ledger() const {return ledger_;}
private:
    Reconstruction()=default;
    Result result_;
    std::string identity_;
    std::vector<CellPos> cells_;
    Ledger ledger_;
};
enum class ExportMode { supported, witness };
struct Structure {
    Bytes nbt;
    CellPos origin{},size{};
    std::size_t listed{},air{};
};
Structure export_structure(const Reconstruction&,std::string_view expected_identity,ExportMode);
} // namespace mcr::house
