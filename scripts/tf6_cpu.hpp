#pragma once
#include "ps2/generated.hpp"

namespace tf6::cpu {
// These loops copy eight pairs, loading both words before each store.
// Only the first seven back edges can yield. Keep the guest register
// values, budget, watchpoints and the original path for partial resumes.
inline std::uint8_t *span64(std::uint32_t p) {
    if (p<=ps2::kRamSize-64) return ps2::g_ram+p;
    if (p-ps2::kScratchpadBase<=ps2::kScratchpadSize-64)
        return ps2::g_spr+(p-ps2::kScratchpadBase);
    return nullptr;
}
template<unsigned S,unsigned D,unsigned N>
inline bool copy64(ps2::Cpu &c) {
    const auto s=c.r[S].w[0], d=c.r[D].w[0];
    if (c.r[N].w[0]!=8 || c.budget<56 || ps2::g_store_ram_end!=ps2::kRamSize ||
        (s-d<64 || d-s<64)) return false;
    const auto *in=span64(s);
    auto *out=span64(d);
    if (!in || !out) return false;
    std::memcpy(out,in,64);
    ps2::set32(c.r[3],ps2::load<std::uint32_t>(in+56));
    ps2::set32(c.r[2],ps2::load<std::uint32_t>(in+60));
    ps2::set32(c.r[N],0);
    ps2::set32(c.r[S],s+64);
    ps2::set32(c.r[D],d+64);
    c.budget-=64;
    return true;
}

// TF6's VU0 matrix-vector operation. No intervening instruction can read
// flags. Keep the original rounding and flush path for each operation,
// then check exceptional lanes once, before touching any guest state.
template<bool Final>
inline bool transform(ps2::Vu0Regs &v) {
    using namespace ps2::vu::v4;
    ps2::u32x4 bad{};
    const auto arg=flush(v.vf[8].uw4);
    const auto a=mul_flushed(flush(v.vf[4].uw4),splat(arg[0]),bad);
    const auto b=mul_flushed(flush(v.vf[5].uw4),splat(arg[1]),bad);
    const auto c=mul_flushed(flush(v.vf[6].uw4),splat(arg[2]),bad);
    const auto d=mul_flushed(flush(v.vf[7].uw4),splat(arg[3]),bad);
    const auto ab=add_flushed(a,b,bad);
    const auto abc=add_flushed(ab,c,bad);
    const auto r=add_flushed(abc,d,bad);
    if (tops(bad)) [[unlikely]] return false;
    if ((v.status&0xc0u)!=0xc0u) [[unlikely]] {
        flags<false>(v,a,15);
        flags<false>(v,ab,15);
        flags<false>(v,abc,15);
    }
    flags<Final>(v,r,15);
    v.acc.uw4=abc;
    v.vf[9].uw4=r;
    return true;
}
}
