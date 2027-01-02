"""Test the actual ship pack reader, pose guards and paused viewer on PC."""
import os,struct,subprocess,tempfile
from pathlib import Path
from build import ART,FORK,require

case=r"""#include "quickmenu.hpp"
#include "ps2/tf6_ships.hpp"
constexpr unsigned kPrimWords=28;
float u2f(unsigned x) { float f; std::memcpy(&f,&x,4); return f; }
unsigned f2u(float f) { unsigned u; std::memcpy(&u,&f,4); return u; }
"""+(FORK/'runtime/src/gs/gpu/tf6_models.inc').read_text('ascii').split('void ship_closeup')[0]+r"""
int main(int argc,char**) {
    auto &pack=tf6ships::pack();
    if (argc>1) return pack.ready?1:0;
    if (!pack.ready) return 1;
    for (unsigned i=0;i<3;i++) {
        const auto &model=pack.ship[i];
        for (int j=0;j<2;j++) {
            std::vector<unsigned> data;
            for (auto &tri:model.ref[j]) {
                unsigned r[28]={};
                for (int k=0;k<3;k++) {
                    auto *v=tri.p[k];
                    float q=1/(12+v[3]);
                    r[4+2*k]=f2u(320+500*q*v[2]);
                    r[5+2*k]=f2u(224-500*q*v[4]);
                    r[15+3*k]=f2u(q*v[0]); r[16+3*k]=f2u(q*v[1]); r[17+3*k]=f2u(q);
                }
                data.insert(data.end(),r,r+28);
            }
            ShipPose pose;
            if (!pose.solve(model,j,data.data(),data.data()+data.size())) return 2;
            auto corrupt=data;
            for (size_t k=4;k<corrupt.size();k+=28) corrupt[k]=f2u(100);
            ShipPose bad;
            if (bad.solve(model,j,corrupt.data(),corrupt.data()+corrupt.size())) return 3;
        }
        for (int width:{640,1280}) {
            quickmenu::Picture p;
            std::vector<unsigned> last;
            for (int yaw:{334,49,154,229}) {
                quickmenu::draw_gallery(width,width*9/16,p,i,yaw,yaw==154?-36:36);
                if (p.x<0 || p.y<0 || p.x+p.width>width || p.y+p.height>width*9/16) return 4;
                if (p.rgba.size()!=size_t(p.width*p.height) || last==p.rgba) return 5;
                if (std::count_if(p.rgba.begin(),p.rgba.end(),[](unsigned c){return (c&255)>90;})<500) return 6;
                last=p.rgba;
            }
        }
    }
    puts("PASS 3 ships, six reference maps, rejected bad poses, 24 gallery views");
}
"""
with tempfile.TemporaryDirectory(dir=ART,prefix='ships101-') as folder:
    d=Path(folder)
    exe=d/'test.exe'
    cpp=d/'test.cpp'
    cpp.write_bytes(case.encode('ascii'))
    subprocess.run(['clang++','-std=c++20','-O2','-I'+str(FORK/'host'),'-I'+str(FORK/'runtime/include'),
                    cpp,FORK/'host/quickmenu.cpp','-o',exe],check=True)
    def run(*args,on='1'):
        subprocess.run([exe,*args],cwd=d,env=dict(os.environ,TF6_SHIPS=on),check=True)
    path=d/'tf6-ships.bin'
    src=(ART/'r101-dev'/path.name).read_bytes()
    run('missing')
    path.write_bytes(src)
    run()
    run('disabled',on='0')
    for broken in [src[:20],src[:-4],src+b'x',src[:1024]+bytes([src[1024]^1])+src[1025:],
                   src[:8]+struct.pack('<I',0xffffffff)+src[12:]]:
        path.write_bytes(broken)
        run('invalid')
    print('PASS missing, disabled, truncated, oversized and damaged ship pack')
