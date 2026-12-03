#include "dump.hpp"
#include "native_json.hpp"
#include "digest.hpp"
#include "image_input.hpp"
#include "run_io.hpp"
#include <algorithm>
#include <bit>
#include <chrono>
#include <fstream>
#include <iostream>
using namespace mcr::house;
namespace fs=std::filesystem;
namespace {
Catalog catalog(char** argv){
    auto lock=cli::source(argv[3]);AssetBytes raw;
    for(const auto& name:locked_asset_names(lock))raw[name]=cli::bytes(fs::path(argv[2])/name);
    return prepare_catalog(lock,raw);
}
Directions profile(std::string_view p){
    if(p!="three"&&p!="four")throw std::invalid_argument("use three or four");
    return {true,false,true,false,p=="four",true};
}
Sampler method(std::string_view s){
    if(s=="nearest")return Sampler::nearest;if(s=="footprint")return Sampler::footprint;
    throw std::invalid_argument("unknown sampler");
}
Gains reference_gains(const fs::path& path,Directions dirs) {
    auto g=detail::json(cli::source(path));Gains out;
    for(int f=0;f<6;++f)if(dirs[f]){auto& v=g.get(std::string(face_names[f]));if(!v.is<picojson::array>()||v.get<picojson::array>().size()!=3)throw std::invalid_argument("invalid reference gain");
        Vector3 a;for(int k=0;k<3;++k)a[k]=v.get(k).get<double>();out[f]=a;}
    return out;
}
using V=picojson::value;using O=picojson::object;
V triple(Vector3 v){return V(picojson::array{V(v[0]),V(v[1]),V(v[2])});}
Gains controls(const Catalog& cat,const fs::path& dir,O* diagnostics=nullptr){
    Gains out;O fits,exposures;
    for(int f:{0,2,5,4}){
        auto name=std::string(face_names[f]);auto e=cli::bytes(dir/("empty_"+name+".png")),o=cli::bytes(dir/("oak_"+name+".png"));
        auto cal=fit_oak(cat,f,decode_frame(e),decode_frame(o));out[f]=cal.gain;
        if(diagnostics){
            exposures[name]=triple(cal.gain);
            fits[name]=V(O{{"mae_rgb",triple(cal.mae)},{"pixels",V(std::int64_t(cal.pixels))},
                            {"empty",V(detail::sha256(e))},{"oak",V(detail::sha256(o))}});
        }
    }
    if(diagnostics)*diagnostics={{"gains",V(exposures)},{"controls",V(fits)}};
    return out;
}
void write_new(const fs::path& p,const V& v){
    if(fs::exists(p))throw std::invalid_argument("output already exists");
    std::ofstream f(p);f.exceptions(std::ios::failbit|std::ios::badbit);f<<v.serialize(true);f.close();
}
// Only the declared partition and candidate ledger enter these jobs. No placements are read.
void write_domains(const Board& b,const fs::path& protocol,const fs::path& dest){
    auto p=detail::json(cli::source(protocol));
    if(!p.is<O>())throw std::invalid_argument("protocol object");
    auto positions=p.get("entrance_lower_upper"),classes=p.get("entrance_classes");
    if(!positions.is<picojson::array>()||positions.get<picojson::array>().size()!=2||!classes.is<O>()||
       !p.get("initial_domain").is<std::int64_t>()||p.get("initial_domain").get<std::int64_t>()!=all_states)
        throw std::invalid_argument("invalid declared entrance partition");
    std::array<std::size_t,2> idx;
    for(int k=0;k<2;++k){
        auto v=positions.get(k);if(!v.is<picojson::array>()||v.get<picojson::array>().size()!=3)throw std::invalid_argument("invalid entrance coordinate");
        CellPos cell;for(int j=0;j<3;++j){if(!v.get(j).is<std::int64_t>())throw std::invalid_argument("integer coordinate required");auto n=v.get(j).get<std::int64_t>();
            if(n<std::numeric_limits<int>::min()||n>std::numeric_limits<int>::max())throw std::invalid_argument("coordinate range");cell[j]=int(n);}
        auto it=std::find(b.cells.begin(),b.cells.end(),cell);if(it==b.cells.end())throw std::invalid_argument("entrance outside ledger");idx[k]=std::size_t(it-b.cells.begin());
    }
    std::map<std::string,int> masks;int seen=0;
    for(auto& [tag,value]:classes.get<O>()){
        if(tag.size()!=1||tag[0]<'A'||tag[0]>'Z'||!value.is<std::int64_t>())throw std::invalid_argument("class tag or mask");
        auto m=value.get<std::int64_t>();if(m<=0||m>all_states||(m&seen))throw std::invalid_argument("overlapping/illegal class");
        seen|=int(m);masks[tag]=int(m);
    }
    if(seen!=all_states||idx[0]==idx[1]||masks.size()!=3)throw std::invalid_argument("incomplete partition");
    if(!fs::create_directory(dest))throw std::invalid_argument("choose a new domains directory");
    auto save=[&](const std::string& tag,const Box& d){std::ofstream f(dest/(tag+".domains"));f.exceptions(std::ios::badbit|std::ios::failbit);
        for(std::size_t i=0;i<d.size();++i)f<<(i?" ":"")<<d[i];f<<'\n';f.close();};
    Box d(b.cells.size(),all_states);save("all",d);
    for(const auto& [l,m]:masks)for(const auto& [u,n]:masks){d[idx[0]]=m;d[idx[1]]=n;save(l+u,d);}
}
constexpr auto usage=
    "domains BOARD PROTOCOL NEW_DIR | geometry BOARD OUT | calibrate ASSETS LOCK CONTROLS OUT | "
    "layers ASSETS LOCK BOARD CONTROLS PROFILE SAMPLER OUT | "
    "reference-layers ASSETS LOCK BOARD GAINS PROFILE SAMPLER OUT | "
    "factors ASSETS LOCK BOARD CONTROLS PROFILE SAMPLER BG.png TARGET.png NEW_FACTORS NEW_MASK | "
    "solve ASSETS LOCK BOARD CONTROLS PROFILE SAMPLER BG.png TARGET.png DOMAIN|- RESULT TRACE [MAX_NODES SECONDS]";
}
int main(int argc,char** argv) {
    try {
        const auto mode=argc>1?std::string_view(argv[1]):std::string_view();
        if(argc==5 && mode=="domains"){write_domains(read_board(cli::source(argv[2])),argv[3],argv[4]);return 0;}
        if(argc==4 && mode=="geometry"){
            auto b=read_board(cli::source(argv[2]));cli::dump_geometry(geometry(Camera(b.camera),b.cells),argv[3]);return 0;
        }
        if(argc==6 && mode=="calibrate"){auto cat=catalog(argv);O d;controls(cat,argv[4],&d);write_new(argv[5],V(d));return 0;}
        if(!((argc==9&&(mode=="layers"||mode=="reference-layers")) || (argc==12&&mode=="factors") ||
             ((argc==13||argc==15)&&mode=="solve")))throw std::invalid_argument(usage);
        using Clock=std::chrono::steady_clock;auto start=Clock::now(); O times;
        auto phase=[&](const char* key){auto now=Clock::now();times[key]=V(std::chrono::duration<double>(now-start).count());start=now;};
        auto cat=catalog(argv);auto b=read_board(cli::source(argv[4]));Camera cam(b.camera);
        auto dirs=profile(argv[6]);auto sampler=method(argv[7]);phase("assets_and_config");
        // Only this explicitly named differential-test mode admits saved gains.
        auto gains=mode=="reference-layers"?reference_gains(argv[5],dirs):controls(cat,argv[5]);
        for(int f=0;f<6;++f)if(!dirs[f])gains[f].reset();
        phase("calibration");auto geo=geometry(cam,b.cells);phase("geometry");
        auto layers=project_layers(cam,geo,cat,gains,sampler);phase("appearance");
        if(argc==9){cli::dump_layers(b.camera.window,layers,argv[8]);return 0;}
        auto bg=decode_frame(cli::bytes(argv[8])),target=decode_frame(cli::bytes(argv[9]));phase("frame_decode");
        auto factors=compile_image(b.camera.window,layers,bg,target);phase("factors");
        if(mode=="factors"){cli::new_pair(argv[10],argv[11]);cli::dump_factors(factors,argv[10],argv[11]);}
        else{cli::solve_files(factors.problem(),argc-10,argv+10);phase("problem_search_and_write");}
        std::cout<<"timing="<<V(times).serialize()<<'\n';
    }catch(const std::exception& e){std::cerr<<"house render: "<<e.what()<<'\n';return 1;}
}
