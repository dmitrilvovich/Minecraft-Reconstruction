#include "mcr/house/render.hpp"
#include "digest.hpp"
#include "assets.inc" // generated test-only from actual locked files, never linked to production
#include "portable_expected.hpp"
#include <iostream>
#include <stdexcept>
using namespace mcr::house;
int main(){
    try{
        const auto assets=original_assets();auto cat=prepare_catalog(lock_json,assets);const auto board=read_board(board_json);Camera cam(board.camera);
        // Frozen genuine direction gains for this renderer-only portability comparison.
        Gains gains;gains[0]=Vector3{.799608934500364,.8034435292282791,.8097144048440588};
        gains[2]=Vector3{.6023738135033895,.6030710409771002,.6096370104578755};
        gains[5]=Vector3{.5001254639001083,.501407105677693,.5053069286265878};
        int i=0;for(bool up:{false,true}){
            if(up)gains[4]=Vector3{1,1,1.004382981015651};
            for(auto method:{Sampler::nearest,Sampler::footprint}){
                std::string combined;
                for(const CellPos& cell:board.cells){
                    auto layers=project_layers(cam,geometry(cam,std::span(&cell,1)),cat,gains,method);const auto& l=layers[0];
                    std::vector<std::uint8_t> bytes=l.eligible;
                    for(const auto& s:l.samples){
                        for(int n=0;n<4;++n)bytes.push_back(static_cast<std::uint8_t>(s.pixel>>(8*n)));
                        for(double d:s.depth)bytes.push_back(d<std::numeric_limits<double>::infinity());
                        for(auto rgb:s.rgb)bytes.insert(bytes.end(),rgb.begin(),rgb.end());
                    }
                    combined+=detail::sha256(bytes);
                }
                auto got=detail::sha256({reinterpret_cast<const std::uint8_t*>(combined.data()),combined.size()});
                if(got!=expected[i++])throw std::runtime_error("portable layer disagreement: "+got);
            }
        }
        // Changing the decoded asset, or the shipped lock, must stop preparation.
        auto bad=assets;auto& model=bad.at("assets/minecraft/blockstates/stone.json");model={'{','}'};
        bool rejected=false;try{(void)prepare_catalog(lock_json,bad);}catch(const std::exception&){rejected=true;}
        if(!rejected)throw std::runtime_error("modified model accepted");
        std::cout<<"Portable Java 26.3 assets and four complete house RGB8/mask/index/hit fingerprints passed.\n";
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
