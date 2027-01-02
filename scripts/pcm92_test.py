"""Differential PCM test against the unmodified generated instruction blocks."""
import re,subprocess,tempfile
from build import ROOT,FORK,ART
import cpu80,iop82

name='tf6_iop.cpp'
base=cpu80.inject(name,(FORK/'generated/tf6'/name).read_bytes())
def cluster(data):
    return data.decode('ascii').split('namespace group_96 {')[0]
reference=cluster(base).replace('namespace group_0 {','namespace reference {')
candidate=cluster(iop82.inject(name,base))
loads=[]
for i in [*range(46,50),*range(68,96)]:
    pc=re.search(r'check_words\(ram \+ (0x[0-9A-F]+)u, kWords_'+str(i)+',',reference)[1]
    loads.append(f'    std::memcpy(a.ram+{pc},reference::kWords_{i},sizeof(reference::kWords_{i}));')
driver=r"""
#include <random>
#include <cstdio>
struct State {
    std::uint32_t r[32],hi,lo,watch;
    std::uint64_t lines[512],epoch;
    unsigned char ram[0x200010];
} a,b;
int main() {
LOADS
    std::mt19937 rng(123);
    for (unsigned test=1;test<=1500;++test) {
        const bool mix=test&1;
        unsigned start=mix?46:68, pc=mix?0x5f7f0:0x6086c;
        for(auto &v:a.r)v=rng();
        a.r[0]=0;
        a.epoch=test;
        a.watch=test%31==0;
        std::memset(a.lines,0,sizeof(a.lines));
        if(test%37==0) a.lines[3]=1;
        for(unsigned i=0;i<64;++i){
            std::int32_t v=mix?std::int32_t(rng()):std::int32_t(rng()%65535)-32767;
            if(!mix && test%6==0 && i==test%14)v=test%12==0?-32768:32768;
            std::memcpy(a.ram+0x2000+4*i,&v,4);
        }
        a.r[7]=(test%19)?0x3000:0x2000;
        if(mix) {
            a.r[6]=0x2000; a.r[4]=a.r[6]+62; a.r[3]=a.r[7]+124;
            a.r[8]=1+test%3;
        } else {
            a.r[8]=0x2000; a.r[6]=a.r[8]+60; a.r[4]=a.r[7]+30; a.r[16]=32767;
        }
        const int budget=test%5==0?int(rng()%400)+64:600;
        auto ctx=[&](State &s){
            return ps2::iop::live::NativeCtx{s.r,&s.hi,&s.lo,s.ram,s.lines,&s.epoch,&s.watch,budget,pc,pc+4};
        };
        b=a;
        auto x=ctx(a),y=ctx(b);
        int u=reference::run_cluster(&x,start),v=group_0::run_cluster(&y,start);
        if(u!=v || x.next!=y.next || x.after!=y.after || x.budget!=y.budget || std::memcmp(&a,&b,sizeof(a))) {
            std::printf("FAIL %u PC %x %x, budget %lld %lld\n",test,x.next,y.next,(long long)x.budget,(long long)y.budget);
            for(int k=0;k<32;++k) if(a.r[k]!=b.r[k])std::printf("r%d %x %x\n",k,a.r[k],b.r[k]);
            return 1;
        }
    }
    std::puts("PASS 1500 PCM cases including overlap, short budgets, watched writes and clipping");
}
"""
with tempfile.TemporaryDirectory(prefix='pcm92-',dir=ART) as temp:
    from pathlib import Path
    cpp=Path(temp)/'pcm.cpp'
    exe=cpp.with_suffix('.exe')
    cpp.write_bytes((reference+candidate+driver.replace('LOADS','\n'.join(loads))).encode('ascii'))
    subprocess.run(['clang++','-std=gnu++20','-O2','-I'+str(ROOT/'scripts'),'-I'+str(FORK/'runtime/include'),cpp,'-o',exe],check=True)
    subprocess.run([exe],check=True)
