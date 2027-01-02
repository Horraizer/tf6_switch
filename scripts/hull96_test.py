"""Run the runtime hull selection code against synthetic GS write history."""
import subprocess
import tempfile
from pathlib import Path
from build import ART, FORK, require

source=(FORK/'runtime/src/gs/gpu/gpu.cpp').read_text(encoding='utf8')
start=source.index('bool g_tf6_hull = false;')
end=source.index('std::uint64_t fresh_id()',start)
body=source[start:end]
require('struct HullTexture' in body and 'bool hull_material(' in body,'Missing hull code')
case="""#include <algorithm>
#include <cstdint>
#include <cstdio>
constexpr unsigned PSMT8=0x13;
struct {
    std::uint64_t touched[512], page_seq[512], block_seq[16384];
} g_id{};
"""+body+"""
#define CHECK(x) do { if (!(x)) { std::printf("FAIL line %d\\n",__LINE__); return 1; } } while (0)
int main() {
    unsigned s[32]={};
    s[0]=0x6a0b; s[7]=0xa8200; s[9]=128; s[13]=2; s[14]=PSMT8; s[15]=0x707;
    for (unsigned base : {0u,13442u,14538u,14634u,15450u,16320u}) {
        g_id={};
        g_hull={base,10};
        s[12]=base;
        g_tf6_hull=false;
        CHECK(!hull_material(s));
        g_tf6_hull=true;
        CHECK(hull_material(s));
        for (int k : {0,7,9,12,13,14,15}) {
            s[k]^=1;
            CHECK(!hull_material(s));
            s[k]^=1;
        }
        for (unsigned b=base&~31u; b<=((base+63u)|31u); ++b) {
            g_id={};
            g_hull={base,10};
            g_id.touched[b>>5]=g_id.block_seq[b]=10;
            CHECK(hull_material(s));
            g_id.touched[b>>5]=g_id.block_seq[b]=11;
            CHECK(hull_material(s)==(b<base || b>=base+64));
            g_hull={base,10};
            g_id.touched[b>>5]=g_id.page_seq[b>>5]=12;
            CHECK(!hull_material(s));
        }
    }
    g_hull={16321,10};
    s[12]=16321;
    CHECK(!hull_material(s));
    std::puts("PASS hull materials, shared pages, block writes and wrap guard");
}
"""
with tempfile.TemporaryDirectory(dir=ART,prefix='hull96-') as tmp:
    cpp=Path(tmp)/'test.cpp'
    exe=Path(tmp)/'test.exe'
    cpp.write_bytes(case.encode('ascii'))
    subprocess.run(['clang++','-std=c++20','-O2',cpp,'-o',exe],check=True)
    subprocess.run([exe],check=True)
