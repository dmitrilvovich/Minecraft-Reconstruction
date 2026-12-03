#pragma once
#include "mcr/house/search.hpp"
#include <algorithm>
#include <bit>
namespace mcr::house::detail {
// World counts need only products by 1..13 and sums of disjoint boxes.
struct Count {
    static constexpr std::uint32_t radix = 1000000000;
    std::vector<std::uint32_t> digits{0}; // little endian, base 10^9
    static Count volume(const Box& box) {
        Count out; out.digits[0]=1;
        for (int m : box) {
            std::uint64_t carry=0;
            for (auto& d : out.digits) {
                const auto v=std::uint64_t(d)*std::popcount(static_cast<unsigned>(m))+carry;
                d=static_cast<std::uint32_t>(v%radix); carry=v/radix;
            }
            if (carry) out.digits.push_back(static_cast<std::uint32_t>(carry));
        }
        return out;
    }
    void add(const Count& other) {
        digits.resize(std::max(digits.size(),other.digits.size()));
        std::uint32_t carry=0;
        for (std::size_t i=0;i<digits.size();++i) {
            auto v=digits[i]+(i<other.digits.size()?other.digits[i]:0)+carry;
            digits[i]=v%radix; carry=v/radix;
        }
        if (carry) digits.push_back(carry);
    }
    std::string str() const {
        std::string s=std::to_string(digits.back());
        for (std::size_t i=digits.size()-1;i>0;--i) {
            auto chunk=std::to_string(digits[i-1]); s.append(9-chunk.size(),'0'); s+=chunk;
        }
        return s;
    }
};
}
