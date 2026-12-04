#include "mcr/house/pipeline.hpp"
#include "digest.hpp"
#include "lodepng.h"
#include "puff.h"
#include <algorithm>
#include <cstdlib>
#include <memory>
#include <stdexcept>

namespace mcr::house {
namespace {
void need(bool p,const char* message){if(!p)throw std::invalid_argument(message);}
struct Reader {
    ByteView data;
    ByteView take(std::size_t n){need(n<=data.size(),"truncated archive or PNG");auto v=data.first(n);data=data.subspan(n);return v;}
    unsigned le(int n){auto v=take(n);unsigned x=0;for(int i=n;i--;)x=(x<<8)|v[i];return x;}
};
unsigned be(ByteView b){unsigned v=0;for(auto x:b)v=(v<<8)|x;return v;}
std::string name_of(ByteView v){return {v.begin(),v.end()};}
unsigned crc(ByteView b){return lodepng_crc32(b.data(),b.size());}
Bytes inflate_exact(ByteView src,unsigned size){
    // puff builds its two fixed Huffman tables lazily. Initialize them once before concurrent reads.
    static const bool ready=[] {unsigned char src[]={3,0},dst{};unsigned long n=1,m=2;return puff(&dst,&n,src,&m)==0;}();
    need(ready && src.size()<=capture_limit,"invalid deflate input");
    Bytes dst(std::max(size,1u));unsigned long n=size,m=static_cast<unsigned long>(src.size());
    need(puff(dst.data(),&n,src.data(),&m)==0 && n==size && m==src.size(),"invalid, oversized or trailing deflate stream");
    dst.resize(size);return dst;
}
void extras(ByteView b){Reader r{b};while(!r.data.empty()){
    auto id=r.le(2),size=r.le(2);need(id!=1 && id!=0x7075 && id!=0x9901,"unsupported ZIP64, alternate name or encryption");
    r.take(size);
}}
std::set<std::string> roles(){
    std::set<std::string> s={"empty_house.png","empty_end.png","a.png","a_repeat.png","b.png","b_repeat.png"};
    for(auto f:{"south","east","down","up"})for(auto prefix:{"oak_","empty_"})s.insert(std::string(prefix)+f+".png");
    return s;
}
struct Member{std::string name;unsigned flags,method,crc,packed,size,offset;};
Files members(ByteView z,std::set<std::string> missing,const std::set<std::string>& optional){
    need(z.size()>=22 && z.size()<=capture_limit,"invalid capture ZIP size");
    // EOCD may have a comment; its declared end must be the archive's actual end.
    std::size_t at=z.size()-22, low=at>65535?at-65535:0;
    for(;;){Reader r{z.subspan(at)};if(r.le(4)==0x06054b50 && (z[at+20]+256u*z[at+21])==z.size()-at-22)break;
        need(at>low,"missing ZIP end record");--at;}
    Reader end{z.subspan(at+4)};need(end.le(2)==0 && end.le(2)==0,"multi-disk archive");
    auto count=end.le(2);need(count==end.le(2)&&count>=missing.size()&&count<=missing.size()+optional.size(),"invalid member count");
    auto length=end.le(4),offset=end.le(4);need(offset<=at && length==at-offset,"invalid central directory");
    Reader central{z.subspan(offset,length)};std::set<std::string> seen;std::vector<Member> entries;
    for(unsigned i=0;i<count;++i){
        need(central.le(4)==0x02014b50,"invalid directory entry");central.take(4);
        Member m{};m.flags=central.le(2);m.method=central.le(2);central.take(4);
        m.crc=central.le(4);m.packed=central.le(4);m.size=central.le(4);
        auto n=central.le(2),ex=central.le(2),comment=central.le(2);
        need(central.le(2)==0,"multi-disk member");central.take(2);auto attr=central.le(4);m.offset=central.le(4);
        m.name=name_of(central.take(n));extras(central.take(ex));central.take(comment);
        need(seen.insert(m.name).second,"duplicate ZIP member");
        if(!missing.erase(m.name) && !optional.contains(m.name))
            throw std::invalid_argument("unexpected capture role or unsafe name: "+m.name);
        unsigned type=(attr>>16)&0170000;
        need((!type||type==0100000)&&!(attr&0x18),"non-regular ZIP member");
        need((m.method==0||m.method==8)&&!(m.flags&~(m.method==8?0x080e:0x0808)),"unsupported ZIP method or flags");
        need(m.size<=member_limit && m.offset<offset,"invalid member size or offset");entries.push_back(m);
    }
    need(missing.empty()&&central.data.empty(),"missing role or extra central records");
    std::sort(entries.begin(),entries.end(),[](auto& a,auto& b){return a.offset<b.offset;});
    Files files;std::size_t pos=0;
    for(const auto& m:entries){
        need(m.offset==pos,"overlapping, prefixed or unlisted ZIP data");
        Reader local{z.subspan(pos,offset-pos)};need(local.le(4)==0x04034b50,"invalid local record");
        local.take(2);need(local.le(2)==m.flags && local.le(2)==m.method,"ZIP flags or method mismatch");local.take(4);
        auto c=local.le(4),p=local.le(4),s=local.le(4),n=local.le(2),e=local.le(2);bool desc=m.flags&8;
        need((c==m.crc||(desc&&!c))&&(p==m.packed||(desc&&!p))&&(s==m.size||(desc&&!s)),"ZIP header size/CRC mismatch");
        need(name_of(local.take(n))==m.name,"ZIP filename mismatch");extras(local.take(e));auto packed=local.take(m.packed);
        if(desc){auto check=local.le(4);if(check==0x08074b50)check=local.le(4);
            need(check==m.crc && local.le(4)==m.packed && local.le(4)==m.size,"invalid data descriptor");}
        pos=offset-local.data.size();
        need(m.method || m.size==packed.size(),"stored size mismatch");
        auto bytes=m.method?inflate_exact(packed,m.size):Bytes(packed.begin(),packed.end());
        need(crc(bytes)==m.crc,"ZIP CRC mismatch");files.emplace(m.name,std::move(bytes));
    }
    need(pos==offset,"unlisted local records");return files;
}
void little(Bytes& out,unsigned x,int count){while(count--){out.push_back(x&255);x>>=8;}}
void append(Bytes& dst,ByteView s){dst.insert(dst.end(),s.begin(),s.end());}
}
std::string sha(ByteView v){return detail::sha256(v);}
std::string sha(std::string_view s){return sha({reinterpret_cast<const std::uint8_t*>(s.data()),s.size()});}
Bytes bytes_of(std::string_view s){return {s.begin(),s.end()};}
std::vector<Rgb8> capture_png(ByteView b,unsigned w,unsigned h){
    need(w && h && std::uint64_t(w)*h<=max_frame_pixels,"invalid capture raster dimensions");
    constexpr std::array<std::uint8_t,8> sig{137,80,78,71,13,10,26,10};
    Reader r{b};need(b.size()<=member_limit && name_of(r.take(8))==std::string(sig.begin(),sig.end()),"invalid PNG signature/size");
    bool header=false,palette=false,data=false,closed=false,ended=false;unsigned channels=0;Bytes stream;
    while(!r.data.empty()){
        unsigned n=be(r.take(4));auto chunk=r.data;auto kt=r.take(4);for(auto x:kt)need((x>='a'&&x<='z')||(x>='A'&&x<='Z'),"invalid chunk type");
        need(!(kt[2]&32),"invalid reserved chunk bit");auto type=name_of(kt);auto payload=r.take(n);
        need(crc(chunk.first(std::size_t(n)+4))==be(r.take(4)),"PNG CRC mismatch");
        need(header||type=="IHDR","IHDR must be first");
        if(type=="IHDR"){need(!header&&n==13&&be(payload.first(4))==w&&be(payload.subspan(4,4))==h&&payload[8]==8&&
            (payload[9]==2||payload[9]==6)&&!payload[10]&&!payload[11]&&!payload[12],"wrong declared dimensions or not noninterlaced RGB(A)8");
            channels=payload[9]==2?3:4;header=true;
        }else if(type=="IDAT"){need(!closed,"nonconsecutive IDAT");data=true;append(stream,payload);}
        else if(type=="IEND"){need(!n && data && r.data.empty(),"invalid IEND/trailing bytes");ended=true;break;}
        else if(type=="PLTE"){need(!palette&&!data&&n&&n<=768&&n%3==0,"invalid PLTE");palette=true;}
        else{need((kt[0]&32)&&type!="acTL"&&type!="fcTL"&&type!="fdAT"&&type!="tRNS","unsupported PNG chunk");closed=data;}
    }
    need(ended && stream.size()>=6,"missing PNG end or zlib data");
    // LodePNG checks zlib header, Adler, filters and alpha; puff also enforces exact IDAT consumption and output length.
    inflate_exact(ByteView(stream).subspan(2,stream.size()-6),h*(1+w*channels));
    return decode_frame(b,w,h);
}
Capture intake(ByteView b,std::string_view departure){
    if(!departure.empty())throw std::invalid_argument("declared setup departure: "+std::string(departure));
    Capture c;c.originals=members(b,roles(),{"settings.txt","roof_control.png"});
    for(const auto& [n,raw]:c.originals){c.hashes[n]=sha(raw);if(n.ends_with(".png"))c.frames[n]=capture_png(raw);}
    for(auto [a,b]:{std::pair{"empty_house.png","empty_end.png"},{"a.png","a_repeat.png"},{"b.png","b_repeat.png"}})
        if(c.frames.at(a)!=c.frames.at(b))throw std::invalid_argument("repeat/background mismatch: "+std::string(a));
    return c;
}
Capture intake_single(ByteView archive,const CaptureRoles& roles,unsigned w,unsigned h){
    // Flat, portable names only: no path traversal, case aliases or Windows device files.
    std::set<std::string> names,folded,control_files;
    auto add=[&](const std::string& n){
        std::string key=n;for(char& c:key)if(c>='A'&&c<='Z')c=char(c-'A'+'a');
        auto first=key.substr(0,key.find('.'));
        const bool device=first=="con"||first=="aux"||first=="prn"||first=="nul"||
            (first.size()==4&&(first.starts_with("com")||first.starts_with("lpt"))&&first[3]>='0'&&first[3]<='9');
        need(key.ends_with(".png")&&!first.empty()&&n.size()<=128&&!device&&
             key.find_first_not_of("abcdefghijklmnopqrstuvwxyz0123456789_.-")==std::string::npos,"unsafe PNG role name");
        need(folded.insert(key).second,"capture roles must be distinct");names.insert(n);
    };
    add(roles.background);add(roles.target);
    if(roles.background_repeat)add(*roles.background_repeat);
    if(roles.target_repeat)add(*roles.target_repeat);
    for(unsigned i=0;i<6;++i)if(auto& p=roles.controls[i]){
        need(i!=1&&i!=3,"unsupported calibration direction");add(p->empty);add(p->oak);control_files.insert(p->empty);control_files.insert(p->oak);}
    need(!control_files.empty(),"no calibration controls");
    Capture c;c.originals=members(archive,names,{});
    for(auto& [n,raw]:c.originals){
        c.hashes[n]=sha(raw);c.frames[n]=control_files.contains(n)?capture_png(raw):capture_png(raw,w,h);}
    for(auto [primary,repeat]:{std::pair{roles.target,roles.target_repeat},std::pair{roles.background,roles.background_repeat}})
        if(repeat&&c.frames.at(primary)!=c.frames.at(*repeat))throw std::invalid_argument("repeat/background mismatch: "+primary);
    return c;
}
Bytes png(ByteView data,unsigned w,unsigned h,bool rgb){
    need(w&&h&&std::uint64_t(w)*h*(rgb?3:1)==data.size(),"invalid PNG output raster");
    lodepng::State state;state.encoder.auto_convert=0;
    state.info_raw.colortype=state.info_png.color.colortype=rgb?LCT_RGB:LCT_GREY;
    state.info_raw.bitdepth=state.info_png.color.bitdepth=8;
    Bytes out;auto err=lodepng::encode(out,data.data(),w,h,state);
    if(err)throw std::runtime_error(lodepng_error_text(err));return out;
}
Bytes gzip(ByteView data){
    need(data.size()<=member_limit,"structure size");unsigned char* ptr=nullptr;std::size_t n=0;
    auto err=lodepng_deflate(&ptr,&n,data.data(),data.size(),&lodepng_default_compress_settings);
    std::unique_ptr<unsigned char,decltype(&std::free)> guard(ptr,&std::free);
    if(err)throw std::runtime_error(lodepng_error_text(err));
    Bytes out{31,139,8,0,0,0,0,0,0,255};append(out,{ptr,n});little(out,crc(data),4);little(out,unsigned(data.size()),4);return out;
}
Bytes stored_zip(const Files& files){
    need(files.size()<=65535,"ZIP count");Bytes out,central;
    for(auto& [name,data]:files){
        need(!name.empty() && name.size()<65535 && data.size()<=member_limit && out.size()+data.size()<=capture_limit,"ZIP output size");
        auto n=unsigned(data.size()),pos=unsigned(out.size());
        little(out,0x04034b50,4);little(central,0x02014b50,4);little(central,0x0314,2);
        for(auto* p:{&out,&central}){
            little(*p,20,2);little(*p,0,2);little(*p,0,2);little(*p,0,2);little(*p,33,2);
            little(*p,crc(data),4);little(*p,n,4);little(*p,n,4);little(*p,unsigned(name.size()),2);little(*p,0,2);
        }
        little(central,0,2);little(central,0,2);little(central,0,2);little(central,0100644u<<16,4);little(central,pos,4);
        append(central,bytes_of(name));append(out,bytes_of(name));append(out,data);
    }
    auto pos=unsigned(out.size());append(out,central);little(out,0x06054b50,4);little(out,0,4);
    little(out,unsigned(files.size()),2);little(out,unsigned(files.size()),2);little(out,unsigned(central.size()),4);little(out,pos,4);little(out,0,2);return out;
}
} // namespace mcr::house
