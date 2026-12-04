#include "host.hpp"
#include "format.hpp"
namespace mcr::house::host {
void export_pack(const fs::path& root,const std::vector<Selected>& selected,const O& inv,
                 const std::string& seal_id,const std::string& board_hash,const std::string& ledger_hash,bool general){
    need(!selected.empty(),"no certified target selected for export");Files pack,sidecars;
    pack["pack.mcmeta"]=bytes_of(text(J(O{{"pack",J(O{{"description",J(general?"MCR certified reconstruction (Java 26.3)":"MCR certified house reconstructions (Java 26.3)")},
        {"min_format",array(std::array{121,0})},{"max_format",array(std::array{121,0})}})}})));
    for(auto& selected_target:selected){auto& [rec,key,target,profile,method,result_sha,trace_sha,original_file]=selected_target;
        need(general?target=="scene":(target=="a"||target=="b"),"unknown target role");
        std::string name=general?"scene":(target=="a"?"open":"filled");
        need(inv.at(key+"/results.json")==J(result_sha)&&inv.at(key+"/traces.json")==J(trace_sha),"sealed result/trace identity mismatch");
        // Match the actual serialized unrestricted result and ordered trace back to the live solve.
        // A valid inventory for another run is not sufficient authority to export this witness.
        auto tree=root.parent_path()/"prediction";
        auto results=source(tree/key/"results.json"),traces=source(tree/key/"traces.json");
        need(sha(results)==result_sha&&sha(traces)==trace_sha&&detail::json(results).get("all")==detail::json(format::result_text(rec.result()))&&
             detail::json(traces).get("all")==detail::json(format::trace_text(rec.result())),"sealed unrestricted result differs from live solve");
        auto input=inv.at("originals/"+original_file).get<std::string>();
        auto objective=inv.at(key+"/objective.mcrf").get<std::string>();
        auto expected=result_identity(board_hash,ledger_hash,key,input,objective,
            general?inv.at("configuration.json").get<std::string>():"");
        const auto& r=rec.result();O templates;Structure s;
        for(auto mode:{ExportMode::supported,ExportMode::witness}){
            auto kind=mode==ExportMode::supported?"supported":"witness";s=export_structure(rec,expected,mode);
            auto file=name+"_"+kind+".nbt";sidecars[name+"/"+file]=s.nbt;need(pack.emplace("data/mcr/structure/"+file,s.nbt).second,"duplicate export");
            templates[kind]=J(O{{"file",J(file)},{"listed",num(s.listed)},{"air",num(s.air)},{"nonair",num(s.listed-s.air)},
                {"omitted",num(rec.cells().size()-s.listed)},{"sha256",J(sha(s.nbt))}});
        }
        A cells,boxes;for(auto& b:r.boxes)boxes.push_back(array(b));
        for(std::size_t i=0;i<rec.cells().size();++i){auto xyz=rec.cells()[i],local=xyz;for(int j=0;j<3;++j)local[j]-=s.origin[j];
            auto m=r.supported_masks->at(i);A possible;for(int j=0;j<states;++j)if(m&(1<<j))possible.emplace_back(rec.ledger()[j]);
            cells.emplace_back(O{{"id",num(i)},{"local_xyz",array(local)},{"original_xyz",array(xyz)},{"supported_mask",num(m)},
                {"possible_states",J(possible)},{"witness",J(rec.ledger()[r.witness[i]])}});
        }
        sidecars[name+"/"+name+".json"]=bytes_of(text(J(O{{"target",J(target)},{"profile",J(profile)},{"sampler",J(method)},{"hypothesis",J("all")},
            {"solver_certified",J(true)},{"independently_verified",J(false)},{"best_cost",J(r.best_cost)},{"optimal_worlds",J(*r.optimal_scene_count)},
            {"origin_xyz",array(s.origin)},{"size_xyz",array(s.size)},{"DataVersion",num(5023)},{"seal",J(seal_id)},{"board_sha256",J(board_hash)},
            {"ledger_sha256",J(ledger_hash)},{"result_file",J(key+"/results.json")},{"result_sha256",J(result_sha)},{"trace_sha256",J(trace_sha)},
            {"input_sha256",J(input)},{"objective_sha256",J(objective)},{"objective_identity",J(expected)},{"state_ledger",array(rec.ledger())},
            {"templates",J(templates)},{"joint_boxes",J(boxes)},{"cells",J(cells)}})));
    }
    sidecars[general?"mcr-reconstruction-26.3.zip":"mcr-house-reconstruction-26.3.zip"]=stored_zip(pack);
    need(fs::create_directory(root),"choose a new export directory");for(auto& [n,b]:sidecars)write(root/n,b);
}
}
