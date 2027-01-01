// Build against the actual IOP core. Compare every byte with blocks off.
#include <cstdio>
#include <cassert>
#include <random>
#include <cstring>
static unsigned long long packed_samples = 0;
#define TF6_COUNT_MIX(n) (packed_samples += (n))
#include "cpu.cpp"

int main(int argc, char **argv) {
    using namespace ps2::iop;
    assert(argc==2);
    reset();
    std::mt19937 rng(84);
    constexpr unsigned start=0x60408;
    auto *out=std::fopen("trace.bin","wb");
    assert(out);
    unsigned char code[992];
    FILE *f=std::fopen(argv[1],"rb");
    assert(f && std::fread(code,1,sizeof code,f)==sizeof code);
    std::fclose(f);
    unsigned cases=0;
    for(unsigned i=0;i<31*8;++i) {
        for(unsigned length : {1u,7u,8u,9u,15u,16u,31u,32u,47u,55u,63u,64u,65u,127u,248u}) {
            if(i+length>248)continue;
            for(unsigned k=0;k<5;++k) {
                std::memcpy(g_ram+start,code,sizeof code);
                Cpu c{};
                for(auto &x:c.r)x=rng();
                c.r[0]=0;
                c.r[8]=0x150000;
                c.r[6]=c.r[8]+62;
                c.r[7]=k==2?c.r[8]+2:0x150080;
                c.r[4]=c.r[7]+124+(k==3?4:0);
                for(unsigned j=0;j<320;j++)g_ram[0x150000+j]=rng();
                if(k==1)g_ram[start+((i+length-1)/8)*32+20]^=0x40;
                c.pc=(start+4*i)|(k==4?0x80000000u:0u);
                c.npc=c.pc+4;
                auto budget=static_cast<std::int64_t>(length);
                execute(c,budget);
                assert(c.pc==((start+4*(i+length))|(k==4?0x80000000u:0u)) &&
                       c.npc==c.pc+4 && budget==-1);
                assert(std::fwrite(&c,1,sizeof c,out)==sizeof c);
                assert(std::fwrite(g_ram+0x150000,1,320,out)==320);
                ++cases;
            }
        }
    }
    assert(!std::fclose(out));
    std::printf("cases=%u packed=%llu\n",cases,packed_samples);
    if(std::getenv("PS2_IOP_BLOCKS")[0]=='1' && !packed_samples)return 1;
}
