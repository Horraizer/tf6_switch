"""Exercise the actual 2x pass planner without retail files or a GPU."""
import subprocess
import tempfile
from pathlib import Path
from build import ART, FORK

source=(FORK/'runtime/src/gs/gpu/gpu.cpp').read_text(encoding='utf8')
def section(start,end):
    a=source.index(start)
    return source[a:source.index(end,a)]

case=r"""#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <vector>
using WGPURenderPipeline=void *;
constexpr unsigned kHwSize=2048, kHwSlots=8, kPrimWords=28;
bool g_gsreplay_skip_prepare=false;
unsigned g_scale=1, g_surface_width=1280, g_surface_height=720;
struct { bool capturing=false; } g_bench;
struct { std::vector<unsigned> words; } g_shapes;
std::vector<unsigned> g_arena(64);
unsigned g_param_records[2][16]={};
""" + section('struct HullWindow {','std::vector<HwPass> g_hw_passes;') + section(
    'HullWindow plan_hull(', 'void submit(WGPUTextureView present_view = nullptr) {') + r"""
#define CHECK(x) do { if (!(x)) { std::printf("FAIL line %d\n", __LINE__); return 1; } } while (0)
int main() {
    g_shapes.words.resize(10*kPrimWords);
    g_param_records[0][0]=64;
    g_param_records[1][0]=64+4*kPrimWords;
    g_param_records[1][5]=12;
    g_arena[12]=1;
    g_arena[13]=0;
    auto rect=[](unsigned i,unsigned a,unsigned b,unsigned c,unsigned d){
        auto *p=g_shapes.words.data()+i*kPrimWords;
        p[2]=a|(b<<16); p[3]=c|(d<<16);
    };
    rect(0,0,0,639,447);
    g_shapes.words[1]=1;
    rect(2,120,100,130,118);
    rect(4,501,400,550,410);
    rect(5,100,100,143,118);
    HwPass hp{};
    hp.x1=639; hp.y1=447;
    auto run=[&](unsigned key,unsigned start,unsigned count,unsigned group){
        hp.runs.push_back({key,128,start,count,group,0,0,639,447,false});
    };
    run(0x4006,0,1,0);
    run(0xa97,1,3,0);
    run(kHullKey|0xa97,0,1,1);
    run(0x452,2,1,0);
    run(0x492,2,1,0);
    run(0xa97,2,1,0);
    run(0x492,1,1,1);
    std::vector<HwRun> out;
    auto plan=[&] {return plan_hull(hp,out);};
    CHECK(!plan().valid());
    g_tf6_hires=true;
    CHECK(!plan().valid());
    g_hull_present=&hp;
    auto w=plan();
    CHECK(w.x0==96 && w.y0==96 && w.x1==147 && w.y1==122);
    CHECK(out.size()==6 && (out[0].key&kClearMask));
    CHECK(out[1].first==2 && out[1].count==1 && (out[1].key&(8u<<21)));
    CHECK(out[2].key==hp.runs[2].key && out[2].draw_param==1);
    CHECK((out[3].key&kClearMask) && (out[4].key&(8u<<21)) && (out[5].key&kClearMask));
    for (auto &r:out) CHECK(r.x0==192 && r.y0==1216 && r.x1==295 && r.y1==1269);
    CHECK(hp.runs[1].count==3 && hp.runs[1].key==0xa97);
    rect(5,0,0,639,447);
    CHECK(plan().valid() && out[0].x0==0 && out[0].x1==1279 &&
          out[0].y0==1024 && out[0].y1==1919);
    hp.load_depth=true; CHECK(!plan().valid() && out.empty()); hp.load_depth=false;
    hp.rt_slot=0; CHECK(!plan().valid()); hp.rt_slot=-1;
    g_scale=2; CHECK(!plan().valid()); g_scale=1;
    g_surface_width=1920; CHECK(!plan().valid()); g_surface_width=1280;
    g_bench.capturing=true; CHECK(!plan().valid()); g_bench.capturing=false;
    hp.runs[1].key=0x557; CHECK(!plan().valid()); hp.runs[1].key=0xa97;
    hp.runs[1].key|=1u<<16; CHECK(!plan().valid()); hp.runs[1].key=0xa97;
    g_shapes.words[1]=0; CHECK(!plan().valid()); g_shapes.words[1]=1;
    hp.runs[2].key=0xa97; CHECK(!plan().valid());
    std::puts("PASS 2x hull clipping, reordered and merged runs, masks, fallbacks");
}
"""
with tempfile.TemporaryDirectory(dir=ART,prefix='hires97-') as tmp:
    cpp=Path(tmp)/'test.cpp'
    exe=Path(tmp)/'test.exe'
    cpp.write_bytes(case.encode('ascii'))
    subprocess.run(['clang++','-std=c++20','-DPS2_DEKO3D_RENDER','-O2',cpp,'-o',exe],check=True)
    subprocess.run([exe],check=True)
