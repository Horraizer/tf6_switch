#pragma once
#include <cstdint>
#include <cstring>

namespace tf6::pcm {
using u32=std::uint32_t;
using s32=std::int32_t;
using s16=std::int16_t;
using u16=std::uint16_t;

// Limit the shortcut to linear physical RAM and disjoint input/output.
// Only the entry block is necessarily marked when testing the range.
template<bool Mix> inline bool ready(const u32 *r,const std::uint64_t *lines) {
    const u32 src=r[Mix?8:5], dst=r[7];
    constexpr u32 in=Mix?64:32, out=2*in;
    constexpr u32 start=Mix?0x60408:0x66688, size=Mix?1048:712;
    if (src>0x200000-in || dst>0x200000-out ||
        (src<dst+out && dst<src+in) || (dst<((start+size+63)&~63u) && (start&~63u)<dst+out)) return false;
    if (Mix && (r[6]!=src+62 || r[4]!=dst+124)) return false;
    for (u32 i=dst>>6;i<=((dst+out-1)>>6);++i)
        if (lines[i>>6] & (std::uint64_t{1}<<(i&63))) return false;
    return true;
}

template<unsigned Count,unsigned Offset> inline void mix(u32 *r,std::uint8_t *ram,u32 *hi,u32 *lo) {
    s16 input[Count];
    u32 sum[Count];
    std::memcpy(input,ram+r[8]+Offset*2,sizeof input);
    std::memcpy(sum,ram+r[7]+Offset*4,sizeof sum);
    // The guest shifts the low word, even on signed overflow.
    for(unsigned i=0;i<Count;++i)
        sum[i]+=u32(s32(u32(input[i])*r[5])>>8);
    std::memcpy(ram+r[7]+Offset*4,sum,sizeof sum);
    const std::int64_t last=std::int64_t(input[Count-1])*s32(r[5]);
    *lo=u32(last); *hi=u32(std::uint64_t(last)>>32);
    r[12]=*lo;
    r[2]=u32(s32(*lo)>>8);
    r[3]=sum[Count-1];
}

template<bool Mix> inline void apply(u32 *r,std::uint8_t *ram,u32 *hi,u32 *lo) {
    if constexpr(Mix) {
        mix<32,0>(r,ram,hi,lo);
        r[8]+=64; r[6]+=64; r[7]+=128; r[4]+=128;
    } else {
        s16 input[16];
        u16 output[32];
        std::memcpy(input,ram+r[5],sizeof input);
        u32 prev=r[8];
        for(unsigned i=0;i<16;++i) {
            const u32 sample=u32(input[i]);
            output[2*i]=u16(s32(prev+sample)>>1);
            output[2*i+1]=u16(sample);
            prev=sample;
        }
        std::memcpy(ram+r[7],output,sizeof output);
        r[8]=prev; r[3]=u16(prev); r[2]=prev<<16;
        r[5]+=32; r[7]+=64;
    }
    --r[9];
}
}
