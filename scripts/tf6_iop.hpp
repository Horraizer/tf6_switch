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

// Disjoint physical RAM only. Never merge writes to executable lines.
inline bool buffers(const std::uint64_t *lines,u32 src,u32 in,u32 dst,u32 out,u32 first,u32 end) {
    if (src>0x200000-in || dst>0x200000-out || (dst<end && first<dst+out) ||
        (src<dst+out && dst<src+in)) return false;
    for (u32 i=dst>>6;i<=((dst+out-1)>>6);++i)
        if (lines[i>>6] & (std::uint64_t{1}<<(i&63))) return false;
    return true;
}

// The first voice replaces the accumulator. Later voices add into it.
inline bool first_voice(u32 *r,std::uint8_t *ram,u32 *hi,u32 *lo,const std::uint64_t *lines) {
    if (r[0] || r[4]!=r[6]+62 || r[3]!=r[7]+124 ||
        !buffers(lines,r[6],64,r[7],128,0x5f7c0,0x5fb40)) return false;
    s16 input[32];
    u32 out[32];
    std::memcpy(input,ram+r[6],sizeof input);
    for(unsigned i=0;i<32;++i) out[i]=u32(s32(u32(input[i])*r[5])>>8);
    std::memcpy(ram+r[7],out,sizeof out);
    const std::int64_t last=std::int64_t(input[31])*s32(r[5]);
    *hi=u32(std::uint64_t(last)>>32);
    *lo=r[12]=u32(last);
    r[2]=out[31];
    r[6]+=64; r[4]+=64; r[3]+=128; r[7]+=128; --r[8];
    return true;
}

// A complete run of 14 in-range samples leaves the last halfword in
// register 5 for the next cluster. Out-of-range samples take the exact
// guest clipping branches, including their distinct cycle budgets.
inline bool narrow_voice(u32 *r,std::uint8_t *ram,const std::uint64_t *lines) {
    if (r[0] || r[16]!=32767 || r[6]!=r[8]+60 || r[4]!=r[7]+30 ||
        !buffers(lines,r[8],56,r[7],26,0x60840,0x60b00)) return false;
    s32 sample[14];
    s16 out[13];
    std::memcpy(sample,ram+r[8],sizeof sample);
    unsigned bad=0;
    for(unsigned i=0;i<14;++i) bad|=unsigned(u32(sample[i])+32767u>65534u);
    if (bad) return false;
    for(unsigned i=0;i<13;++i) out[i]=s16(sample[i]);
    std::memcpy(ram+r[7],out,sizeof out);
    r[2]=0; r[3]=u32(sample[12]); r[5]=u32(sample[13]);
    return true;
}
}
