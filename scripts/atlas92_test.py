"""Execute the compiled atlas decoder against all expected pixel planes."""
from r4 import catalog,unpack,patch_texture,require,gen,FORK,base
from pathlib import Path
import tempfile,re,subprocess,struct

runner=r"""
#include "tf6_en.hpp"
#include <vector>
namespace ps2 { std::uint8_t g_ram[kRamSize]; }
namespace ps2::gs {
void watch_page(unsigned,const unsigned char *,const unsigned char *,unsigned) {}
void refresh_page(const unsigned char *,const unsigned char *,unsigned) {} }
int main() {
    std::FILE *f=std::fopen("pages.bin","rb");
    if (!f) return 1;
    unsigned n=0,count=0;
    auto *dst=ps2::g_ram+128;
    while (std::fread(&n,4,1,f)==1) {
        if(n<64 || n>ps2::kRamSize-256) return 2;
        std::vector<unsigned char> expected(n);
        if(std::fread(dst,1,n,f)!=n || std::fread(expected.data(),1,n,f)!=n) return 3;
        dst[-1]=dst[n]=77;
        tf6_en::apply(128,n);
        if(dst[-1]!=77 || dst[n]!=77 || std::memcmp(dst,expected.data(),n)) return 4;
        ++count;
    }
    std::printf("%u decoded and checked\n",count);
    return std::ferror(f) || !std::feof(f);
}
"""
h=(gen/'tf6_en.hpp').read_text('ascii')
entries=re.findall(r'\d+u,"([A-Z0-9_]+)",([01])u\}',h)
require(len(entries)==79,'Page inventory')
with tempfile.TemporaryDirectory(dir=base,prefix='atlas92-') as tmp:
    d=Path(tmp)
    cpp=d/'atlas.cpp'
    cpp.write_bytes(runner.encode('ascii'))
    subprocess.run(['clang++','-std=gnu++20','-O2','-I'+str(gen),'-I'+str(FORK/'runtime/include'),cpp,'-o',d/'atlas.exe'],check=True)
    for lang in ('0','1'):
        (d/'tf6-language.txt').write_bytes(b'ru' if lang=='1' else b'en')
        pending={name for name,L in entries if lang==L}
        count=len(pending)
        with (d/'pages.bin').open('wb') as out:
            for name,size,fmt,src in catalog():
                if name not in pending:continue
                raw=unpack(src,size)
                new=patch_texture(name,raw,lang=='1')
                expected=raw[:64]+new+raw[64+len(new):]
                out.write(struct.pack('<I',len(raw))+raw+expected)
                pending.remove(name)
        require(not pending,'Missing pages')
        msg=subprocess.check_output([d/'atlas.exe'],cwd=d)
        require(msg.startswith(str(count).encode() + b' decoded'),str(msg))
        print('PASS',lang,msg.decode().strip())
