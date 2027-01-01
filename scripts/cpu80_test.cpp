#include "ps2/generated.hpp"
#include "tf6_cpu.hpp"
#include <cassert>
#include <chrono>
#include <random>
#include <cstdio>

using namespace ps2;
static std::mt19937 gen80(80);
static void copies() {
    constexpr unsigned scratch=kScratchpadBase;
    for (unsigned src : {0x12000u,scratch+64,kRamSize-64,scratch+kScratchpadSize-64}) {
        for (unsigned dst : {0x20000u,scratch+128,0x12200u}) {
            for (int budget : {56,64,1000}) {
                Cpu c{};
                c.budget=budget;
                set32(c.r[8],src);set32(c.r[4],dst);set32(c.r[6],8);
                for (unsigned j=0;j<16;++j)st32(src+4*j,gen80());
                Cpu expected=c;
                for (unsigned i=0;i<8;++i) {
                    set32(expected.r[3],ld32(src+i*8));
                    set32(expected.r[2],ld32(src+i*8+4));
                    set32(expected.r[6],7-i);
                    set32(expected.r[4],dst+8*(i+1));
                    set32(expected.r[8],src+8*(i+1));
                    expected.budget-=8;
                }
                assert((tf6::cpu::copy64<8,4,6>(c)));
                assert(!std::memcmp(&expected,&c,sizeof(c)));
                for (unsigned j=0;j<16;++j)assert(ld32(src+4*j)==ld32(dst+4*j));
            }
        }
    }
    for(unsigned k=0;k<7;++k) {
        Cpu c{};
        c.budget=k==0?55:64;
        set32(c.r[6],k==1?7:8);
        set32(c.r[8],k==2?kRamSize-60:0x20000);
        set32(c.r[4],k==3?0x20008:k==4?scratch+kScratchpadSize-60:k==5?0x10000000:0x28000);
        auto old=g_store_ram_end;
        if(k==6)g_store_ram_end=0;
        Cpu before=c;
        assert((!tf6::cpu::copy64<8,4,6>(c)));
        assert(!std::memcmp(&before,&c,sizeof(c)));
        g_store_ram_end=old;
    }
    std::puts("PASS transfer state, RAM, scratchpad, overlap, watch and preemption");
}
template<bool final>
static void matrix() {
    unsigned good=0,slow=0;
    for(unsigned i=0;i<120000;++i) {
        Vu0Regs v{};
        v.status=gen80()&0xfff;
        v.mac=gen80();
        for(int reg=4;reg<=9;++reg) for(auto &value:v.vf[reg].w) {
            auto bits=gen80();
            if(i%3==0)bits=(bits&0x807fffffu)|((100+gen80()%50)<<23);
            else if(i%3==1) {
                constexpr unsigned edge[]={0u,0x80000000,1,0x800000,0x7f800000,0x7fc00000,0x7f7fffff,0xbf800000,0x3f800000};
                bits=edge[gen80()%9];
            }
            value=bits;
        }
        auto old=v;
        auto expected=v;
        vu::mulabc4<0>(expected,15,4,expected.vf[8].w[0]);
        vu::maddabc4<0,false,false,true>(expected,15,5,expected.vf[8].w[1]);
        vu::maddabc4<0,false,false,true>(expected,15,6,expected.vf[8].w[2]);
        vu::maddbc4<final,false,false,true>(expected,15,9,7,expected.vf[8].w[3]);
        if (tf6::cpu::transform<final>(v)) {
            ++good;
            assert(!std::memcmp(&v,&expected,sizeof v));
        } else {
            ++slow;
            assert(!std::memcmp(&v,&old,sizeof v));
        }
    }
    assert(good>=40000 && slow>0);
    std::printf("PASS matrix final=%u direct=%u fallback=%u\n",final,good,slow);
}
int main() {
    copies();
    matrix<false>();
    matrix<true>();
}
