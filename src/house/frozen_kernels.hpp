#pragma once
#include <cstdint>

// Implemented once, by the manifest-checked translation units linked in CMakeLists.txt.
extern "C" std::int64_t hs_exact(int, int, const int*, const int*, const int*, const std::int64_t*,
                                  const std::int64_t*, std::int64_t, const int*, int*);
extern "C" void hs_bounds(int, int, const int*, const int*, const int*, const std::int64_t*,
                          const std::int64_t*, std::int64_t, const int*, std::int64_t*, std::int64_t*, std::int64_t*);
extern "C" int mf_sample(int,int,const int*,const int*,const double*,const double*,const double*,const unsigned char*,double*);
