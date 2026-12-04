#include "host.hpp"
#include "format.hpp"
#include <algorithm>
#include <chrono>
#include <iostream>
#include <sstream>

using namespace mcr::house;
using namespace mcr::house::host;
namespace {
using Clock=std::chrono::steady_clock;
double seconds(Clock::time_point start){return std::chrono::duration<double>(Clock::now()-start).count();}
constexpr auto protocol_id="0c5e867ab4c436ac1f1894f63233a919696a29ea5503ae01aaf64b1830afcade";
constexpr auto freeze_id="fb5d7d4823fadd3ca165307222a66fcc0c9f35e2a7069678c72a0c8a4fb2f288";
constexpr auto lock_id="06d59fab29bbaa7c9772b7c6cc8a43eb084dbeff1cec95533dd22950a9223450";
struct Config {
    J card;SingleImageConfig plan;Catalog catalog;
    std::string board_hash,version_hash,ledger_hash,doc,config_hash;
};
Config configure(const fs::path& assets,const fs::path& protocol,bool general){
    Config cfg;cfg.doc=source(protocol);cfg.card=detail::json(cfg.doc);
    auto& card=cfg.card;auto& plan=cfg.plan;auto dir=protocol.parent_path();
    if(general){
        plan=read_single_config(cfg.doc);cfg.config_hash=sha(cfg.doc);cfg.board_hash=sha(card.get("board").serialize());
    }else{
        need(sha(cfg.doc)==protocol_id,"wrong house protocol");
        need(sha(source(dir/"freeze.json"))==freeze_id,"frozen protocol identity");
        auto board_doc=source(dir/card.get("board").get<std::string>());cfg.board_hash=sha(board_doc);
        need(J(cfg.board_hash)==card.get("board_sha256"),"board identity");plan.board=read_board(board_doc);
        need(plan.board.cells.size()==150,"invalid house board");plan.asset_lock="../vanilla_face/asset-lock.json";
        plan.budget={std::uint64_t(card.get("search_nodes_per_call").get<std::int64_t>()),card.get("search_seconds_per_call").get<double>()};
        plan.roles.background="empty_house.png";
        for(int f:{0,2,5,4}){std::string n(face_names[f]);plan.roles.controls[f]=OakPair{"empty_"+n+".png","oak_"+n+".png"};}
    }
    auto lock=source(dir/plan.asset_lock);need(sha(lock)==lock_id,"asset lock identity");
    auto version_doc=source(assets/"version.json");auto version=detail::json(version_doc);
    need(version.get("id")==J("26.3")&&version.get("data_version")==num(5023)&&
         version.get("data_pack_version")==num(121)&&version.get("data_pack_version_minor")==num(0),"wrong Minecraft release");
    AssetBytes raw;for(auto& n:locked_asset_names(lock))raw[n]=read(assets/n,member_limit);
    cfg.catalog=prepare_catalog(lock,raw);cfg.ledger_hash=sha(text(array(cfg.catalog.names)));cfg.version_hash=sha(version_doc);
    return cfg;
}
struct Job {std::string tag;Box domain;};
std::vector<Job> jobs(const Config& cfg,bool campaign){
    Box box(cfg.plan.board.cells.size(),all_states);std::vector<Job> out{{"all",box}};if(!campaign)return out;
    std::array<std::size_t,2> indices{};
    for(int i=0;i<2;++i){auto pos=cfg.card.get("entrance_lower_upper").get(i);CellPos c{};
        for(int j=0;j<3;++j)c[j]=int(pos.get(j).get<std::int64_t>());
        auto it=std::ranges::find(cfg.plan.board.cells,c);need(it!=cfg.plan.board.cells.end(),"unknown entrance coordinate");indices[i]=it-cfg.plan.board.cells.begin();}
    const auto& classes=cfg.card.get("entrance_classes").get<O>();
    for(auto& [l,m]:classes)for(auto& [u,n]:classes){box[indices[0]]=int(m.get<std::int64_t>());box[indices[1]]=int(n.get<std::int64_t>());
        out.push_back({l+u,box});}
    return out;
}
std::pair<Gains,J> calibration(const Catalog& cat,const Capture& c,const CaptureRoles& roles){
    Gains gains;O controls,g;
    for(int f:{0,2,5,4})if(auto& pair=roles.controls[f]){std::string n(face_names[f]);auto& [a,b]=*pair;
        auto v=fit_oak(cat,f,c.frames.at(a),c.frames.at(b));gains[f]=v.gain;g[n]=array(v.gain);
        controls[n]=J(O{{"mae_rgb",array(v.mae)},{"pixels",num(v.pixels)},{"empty",J(c.hashes.at(a))},{"oak",J(c.hashes.at(b))}});
    }return {gains,J(O{{"gains",J(g)},{"controls",J(controls)}})};
}
void rasters(const fs::path& out,const ImageWindow& w,const Raster& r,std::size_t cells){
    auto gray=[&](const char* n,ByteView v){write(out/n,png(v,w.width,w.height,false));};
    if(cells<=254){Bytes map;map.reserve(r.owner.size());for(auto v:r.owner)map.push_back(v==UINT32_MAX?255:std::uint8_t(v));gray("owner.png",map);}
    else{Bytes map;map.reserve(4*r.owner.size());for(auto v:r.owner)for(unsigned shift:{0u,8u,16u,24u})map.push_back(std::uint8_t(v>>shift));
        write(out/"owner.u32le",map);}
    gray("face.png",r.face);if(!r.error.empty())gray("max-channel-error.png",r.error);
    static_assert(sizeof(Rgb8)==3);
    write(out/"prediction.png",png({reinterpret_cast<const std::uint8_t*>(r.prediction.data()),3*r.prediction.size()},w.width,w.height,true));
}
struct Phases{
    double config{},intake{},calibrate{},geometry{},appearance{},factors{},search{},diagnostics{},seal{},exports{};
    unsigned atlases{},objectives{},searches{},unresolved{};
    J report(bool completed=true)const{O fields{{"config_assets",J(config)},{"capture_intake",J(intake)},{"calibration",J(calibrate)},{"geometry",J(geometry)},
        {"appearance",J(appearance)},{"factors",J(factors)},{"search_including_witness_check",J(search)},{"diagnostics",J(diagnostics)},
        {"calibrations",num(1)},{"geometry_preparations",num(1)},
        {"appearance_preparations",num(atlases)},{"objectives",num(objectives)},{"searches",num(searches)},{"unresolved",num(unresolved)}};if(completed){fields["seal_and_verify"]=J(seal);fields["export_and_seal"]=J(exports);}return J(fields);}
};
struct AtlasView {const Config& cfg;const std::vector<CellGeometry>& geo;const std::vector<ProjectedCell>& layers;const Bytes& mask;};
Selected target(const AtlasView& a,const std::vector<Job>& jobs,Budget budget,std::span<const Rgb8> plate,
                std::span<const Rgb8> obs,const std::string& input_hash,const fs::path& tree,
                const std::string& profile,const std::string& method,const std::string& name,const std::string& original,Phases& times){
    auto start=Clock::now();auto key=profile+"/"+method+"/"+name;auto out=tree/key;
    const auto& board=a.cfg.plan.board;auto w=board.camera.window;auto fac=compile_image(w,a.layers,plate,obs,a.mask);auto p=fac.problem();
    auto ft=seconds(start);times.factors+=ft;++times.objectives;
    for(unsigned y=0;y<w.crop_height;++y)for(unsigned x=0;x<w.crop_width;++x)
        need(fac.crop_eligible[y*w.crop_width+x]==a.mask[(y+w.y)*w.width+x+w.x],"objective mask differs");
    std::ostringstream f;f.imbue(std::locale::classic());format::write_factors(f,fac);auto factor=std::move(f).str();write(out/"objective.mcrf",bytes_of(factor));
    auto id=result_identity(a.cfg.board_hash,a.cfg.ledger_hash,key,input_hash,sha(factor),a.cfg.config_hash);
    std::optional<Reconstruction> unrestricted;O results,traces;
    for(const auto& job:jobs){auto t=Clock::now();auto rec=Reconstruction::solve(p,job.domain,budget,board.cells,a.cfg.catalog.names,id);
        times.search+=seconds(t);++times.searches;const auto& r=rec.result();times.unresolved+=!r.certified;
        results[job.tag]=detail::json(format::result_text(r));traces[job.tag]=detail::json(format::trace_text(r));
        if(job.tag=="all")unrestricted=std::move(rec);
    }
    auto& r=unrestricted->result();auto diag=Clock::now();
    auto raster=draw(w,a.geo,a.layers,a.mask,r.witness,r.variant,plate,obs);need(raster.cost==r.best_cost,"prediction cost differs from search");
    rasters(out,w,raster,board.cells.size());times.diagnostics+=seconds(diag);
    auto rs=text(J(results)),ts=text(J(traces));write(out/"results.json",bytes_of(rs));write(out/"traces.json",bytes_of(ts));
    std::size_t owners=0;for(auto& g:fac.groups)owners=std::max(owners,g.front_to_back.size());
    save(out/"timing.json",J(O{{"target_sha256",J(input_hash)},{"objective_sha256",J(sha(factor))},{"factors_seconds",J(ft)},
        {"target_wall_seconds",J(seconds(start))},{"groups",num(fac.groups.size())},{"max_owners",num(owners)}}));
    return {std::move(*unrestricted),key,name,profile,method,sha(rs),sha(ts),original};
}
void transfer(const AtlasView& a,std::span<const Rgb8> background,const fs::path& out){
    const auto& cells=a.cfg.plan.board.cells;Box scene(cells.size()),vs(cells.size());
    for(auto [c,s]:{std::pair{CellPos{1,84,2},4},std::pair{CellPos{2,84,2},5}}){
        auto it=std::ranges::find(cells,c);need(it!=cells.end(),"missing transfer-control coordinate");scene[it-cells.begin()]=s;}
    rasters(out,a.cfg.plan.board.camera.window,draw(a.cfg.plan.board.camera.window,a.geo,a.layers,a.mask,scene,vs,background),cells.size());
}
constexpr auto usage="reconstruct ZIP ASSETS SINGLE_IMAGE_CONFIG NEW_RUN | campaign ZIP ASSETS PROTOCOL NEW_RUN [--deviation TEXT] | reconstruct ZIP ASSETS PROTOCOL NEW_RUN a|b three|four footprint|nearest [--deviation TEXT] | verify RUN PREDICTION_SHA256 [EXPORT_SHA256]";
int run(int argc,char** argv){
    std::string mode=argc>1?argv[1]:"";
    if(mode=="verify"&&(argc==4||argc==5)){fs::path p=argv[2];verify(p/"prediction",p/"prediction.seal.json",argv[3]);
        if(argc==5)verify(p/"exports",p/"exports.seal.json",argv[4]);std::cout<<"seal verified\n";return 0;}
    bool campaign=mode=="campaign";need(campaign||mode=="reconstruct",usage);std::string deviation;
    if(argc>=3&&std::string_view(argv[argc-2])=="--deviation"){deviation=argv[argc-1];need(!deviation.empty(),"empty declared deviation");argc-=2;}
    const bool general=!campaign&&argc==6;
    need(general||argc==(campaign?6:9),usage);
    std::vector<std::string> profiles{"three","four"},methods{"footprint","nearest"},targets{"a","b"};
    if(!campaign&&!general){need(std::ranges::find(targets,argv[6])!=targets.end()&&std::ranges::find(profiles,argv[7])!=profiles.end()&&std::ranges::find(methods,argv[8])!=methods.end(),usage);
        profiles={argv[7]};methods={argv[8]};targets={argv[6]};}
    fs::path root=argv[5],tree=root/"prediction",manifest=root/"prediction.seal.json";
    need(fs::create_directory(root),"choose a new run directory");auto start=Clock::now();Phases t;Capture c;Config cfg;Gains gains;J fits;
    std::string zip_id;std::optional<Camera> camera;std::vector<CellGeometry> geo;Bytes selection;
    try{
        auto phase=Clock::now();auto archive=read(argv[2]);zip_id=sha(archive);
        if(!deviation.empty())throw std::invalid_argument("declared setup departure: "+deviation);
        if(!general)c=intake(archive);
        t.intake=seconds(phase);phase=Clock::now();cfg=configure(argv[3],argv[4],general);t.config=seconds(phase);
        if(general){
            selection=scoring_region(cfg.plan);
            phase=Clock::now();auto w=cfg.plan.board.camera.window;
            c=intake_single(archive,cfg.plan.roles,w.width,w.height);t.intake+=seconds(phase);
            profiles={"calibrated"};targets={"scene"};
            methods={cfg.plan.sampler==Sampler::footprint?"footprint":"nearest"};
        }
        phase=Clock::now();auto fitted=calibration(cfg.catalog,c,cfg.plan.roles);gains=fitted.first;fits=std::move(fitted.second);t.calibrate=seconds(phase);
        phase=Clock::now();camera.emplace(cfg.plan.board.camera,general?Camera::Coverage::clipped:Camera::Coverage::enclosed);
        geo=geometry(*camera,cfg.plan.board.cells);t.geometry=seconds(phase);
    }catch(const std::exception& e){save(root/"setup.json",J(O{{"status",J("INVALID SETUP")},{"reason",J(e.what())},{"archive",J(zip_id)}}));throw;}
    O hashes;for(auto& [n,d]:c.hashes){hashes[n]=J(d);write(tree/"originals"/n,c.originals.at(n));}
    auto identity=general?cfg.config_hash:std::string(freeze_id);
    if(general)write(tree/"configuration.json",bytes_of(cfg.doc));
    save(tree/"setup.json",J(O{{"status",J("VALID")},{general?"configuration_sha256":"freeze",J(identity)},{"original_zip_sha256",J(zip_id)},{"inputs",J(hashes)},
        {"calibration",fits},{"setup_seconds",J(seconds(start))}}));
    auto phase=Clock::now();
    const auto& plate=c.frames.at(cfg.plan.roles.background);auto work=jobs(cfg,campaign);Budget budget=cfg.plan.budget;
    std::vector<Selected> selected;
    for(auto& profile:profiles){auto g=gains;if(profile=="three")g[4].reset();O applied;
        for(unsigned f=0;f<6;++f)if(g[f])applied[std::string(face_names[f])]=array(*g[f]);
        save(tree/profile/"gains.json",J(applied));bool first=true;
        for(auto& method:methods){phase=Clock::now();auto layers=project_layers(*camera,geo,cfg.catalog,g,method=="nearest"?Sampler::nearest:Sampler::footprint);
            auto w=camera->spec.window;auto mask=eligibility(w,layers,selection);
            if(!general)need(J(sha(mask))==cfg.card.get("mask_sha256").get(profile)&&num(std::ranges::count(mask,1))==cfg.card.get("mask_pixels").get(profile),"unfrozen scoring mask");
            auto wall=seconds(phase);t.appearance+=wall;++t.atlases;save(tree/profile/method/"atlas.json",J(O{{"seconds",J(wall)}}));
            if(first){auto m=mask;for(auto& x:m)x*=255;write(tree/profile/"mask.png",png(m,w.width,w.height,false));first=false;}
            AtlasView atlas{cfg,geo,layers,mask};
            for(auto& n:targets){auto file=general?cfg.plan.roles.target:n+".png";
                auto item=target(atlas,work,budget,plate,c.frames.at(file),c.hashes.at(file),tree,profile,method,n,file,t);
                if(!campaign||(profile=="four"&&method=="footprint"))selected.push_back(std::move(item));}
            if(campaign&&c.originals.contains("roof_control.png")){auto tic=Clock::now();transfer(atlas,plate,tree/profile/method/"transfer");t.diagnostics+=seconds(tic);}
        }
    }
    save(tree/"run.json",J(O{{"kind",J(general?"configured single-image reconstruction":"native reconstruction; retrospective migration when replaying published captures")},{"mode",J(mode)},
        {"ledger",array(cfg.catalog.names)},{"ledger_sha256",J(cfg.ledger_hash)},{"board_sha256",J(cfg.board_hash)},{"protocol_sha256",J(general?cfg.config_hash:std::string(protocol_id))},
        {general?"configuration_sha256":"freeze",J(identity)},{"asset_lock_sha256",J(lock_id)},{"version_json_sha256",J(cfg.version_hash)},
        {"prediction_phases",t.report(false)},{"through_predictions_wall_seconds",J(seconds(start))}}));
    phase=Clock::now();auto digest=seal(tree,manifest);auto inventory=verify(tree,manifest,digest);t.seal=seconds(phase);
    phase=Clock::now();bool exportable=std::ranges::all_of(selected,[](auto& x){return x.rec.result().certified;});
    J export_seal;
    if(exportable){
        export_pack(root/"exports",selected,inventory,digest,cfg.board_hash,cfg.ledger_hash,general);
        auto external=root/"exports.seal.json";auto id=seal(root/"exports",external);verify(root/"exports",external,id);export_seal=J(id);
    }
    t.exports=seconds(phase);
    save(root/"receipt.json",J(O{{"prediction_seal_sha256",J(digest)},{"exported",J(exportable)},{"exports_seal_sha256",export_seal},{"independently_verified",J(false)},
        {"total_seconds",J(seconds(start))},{"phases",t.report()}}));
    std::cout<<"prediction seal "<<digest<<"; "<<t.searches<<" searches; "<<(exportable?"exported":"UNRESOLVED; no export")<<"\n";return t.unresolved?2:0;
}
}
int main(int argc,char** argv){try{return run(argc,argv);}catch(const std::exception& e){std::cerr<<"house native: "<<e.what()<<"\n";return 1;}}
