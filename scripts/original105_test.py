"""Check original sound with stale R104 data and validate both subtitle languages."""
from pathlib import Path
import subprocess as sp, tempfile,os
root=Path(__file__).resolve().parents[1]
runtime=root/'upstream/switch/runtime'
code=r"""
#include "disc_folder.cpp"
#include "ps2/tf6_locale.hpp"
#include <cassert>
#include <iostream>
namespace ps2::disc {
Reader readback;
bool open(const std::string&,std::uint64_t,Reader r,Probe){readback=r;return true;}
}
int main(){
    using namespace ps2::disc;
    assert(open_folder("disc_manifest.tsv"));
    assert(tf6::locale::russian());
    for(int ru:{0,1,0,1}) {
        tf6::locale::active().store(ru);
        for(unsigned i=0;i<3;++i) {
            unsigned char out[4096];
            auto pos=2048+i*8192;
            assert(readback(pos+123,out,sizeof(out))==sizeof(out));
            for(unsigned j=0;j<sizeof(out);++j)
                assert(out[j]==(i+10));
        }
    }
    std::cout<<"PASS original audio with stale R104 voice setting and valid or truncated sidecars\n";
}
"""
with tempfile.TemporaryDirectory(dir=root/'artifacts',prefix='original105-') as tmp:
    d=Path(tmp)
    (d/'voice.cpp').write_bytes(code.encode('ascii'))
    (d/'tf6-voice.txt').write_bytes(b'ru\n')
    (d/'tf6-language.txt').write_bytes(b'ru\n')
    mf=['TOTAL_SECTORS 13 LAYER1 0']
    for i in range(3):
        name=str(i)+'.SFD'
        (d/name).write_bytes(bytes([10+i])*8192)
        if i!=1:(d/(name+'.ru')).write_bytes(bytes([77])*(8192-i))
        mf.append(f'FILE 0 {1+i*4} 8192 {name} {name}')
    (d/'disc_manifest.tsv').write_bytes(('\n'.join(mf)+'\n').encode('ascii'))
    def run(*args):sp.run(args,cwd=d,env=dict(os.environ,TF6_ASSETS='1'),check=True)
    for name,path in [('voice',d/'voice.cpp'),('locale',root/'scripts/locale88_test.cpp')]:
        exe=d/(name+'.exe')
        run('clang++','-std=c++20','-O2','-I'+str(runtime/'include'),'-I'+str(runtime/'src'),path,'-o',exe)
        if name=='voice':run(exe)
        else:
            for lang in ('en','ru'):
                (d/'tf6-language.txt').write_bytes(lang.encode('ascii'))
                run(exe,lang)
