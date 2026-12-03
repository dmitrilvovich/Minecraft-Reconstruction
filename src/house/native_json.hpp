#pragma once
#define PICOJSON_USE_INT64
#include "picojson.h"
#include <cctype>
#include <stdexcept>
#include <string_view>
namespace mcr::house::detail {
inline picojson::value json(std::string_view s) {
    picojson::value v;std::string err;
    auto it=picojson::parse(v,s.begin(),s.end(),&err);
    while(it!=s.end() && std::isspace(static_cast<unsigned char>(*it))) ++it;
    if(!err.empty() || it!=s.end())throw std::invalid_argument("invalid JSON: "+err);
    return v;
}
}
