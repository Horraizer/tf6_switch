"""Switch the live menu in both directions using actual TF6 tables and planes."""
import struct,subprocess,tempfile
from pathlib import Path
from r4 import GAME,BOOT,FORK,catalog,unpack,gen,base,require

runner=r"""
#include "tf6_en.hpp"
#include "ps2/tf6_text.hpp"
#include <cassert>
#include <string>
namespace ps2 { std::uint8_t g_ram[kRamSize]; }
static unsigned page_mask=0,updated=0;
namespace ps2::gs {
void watch_page(unsigned i,const unsigned char *a,const unsigned char *b,unsigned n) {
    assert(i<5 && n>0 && a && b);
    page_mask|=1u<<i;
}
void refresh_page(const unsigned char *a,const unsigned char *b,unsigned n) {
    assert(n && a && b);
    ++updated;
}
}
int main(int argc,char **argv) {
    using namespace tf6::locale;
    assert(argc==2);
    const bool start=std::string(argv[1])=="ru";
    auto *ram=ps2::g_ram;
    FILE *f=std::fopen("menu.bin","rb");
    assert(f && std::fread(ram+0x260000,1,0x20000,f)==0x20000);
    unsigned n=0,at=0x400000;
    while (std::fread(&n,4,1,f)==1) {
        assert(n<0x40000 && std::fread(ram+at,1,n,f)==n);
        tf6_en::apply(at,n);
        at+=0x40000;
    }
    std::fclose(f);
    assert(installed && page_mask==31 && russian()==start && ram[option]==start);
    auto verify=[&](bool ru) {
        assert(russian()==ru);
        assert(std::strcmp(reinterpret_cast<char*>(ram+option+8),"LANGUAGE")==0 ? !ru : ru);
        const char *phrase="A simulated consciousness.";
        assert(bool(std::strcmp(translate(phrase),phrase))==ru);
        for (auto &r:tf6_en::live) {
            assert(r.offset && !r.plane[ru].empty());
            assert(!std::memcmp(ram+r.offset,r.plane[ru].data(),r.plane[ru].size()));
        }
        assert(ram[0x2604e8]==(ru?116:110));
        assert(ram[0x260538]==(ru?128:110));
        // DEFAULT is immediately below LANGUAGE and the next row is blank.
        auto word=[&](unsigned off) { unsigned v; std::memcpy(&v,ram+off,4); return v; };
        assert(word(0x260558)==(ru?option+24:0x27a7d8));
        assert(word(0x260574)==0x1bf400 && word(0x260580)==0x27a798);
        assert(word(0x260584)==1 && word(0x260564)==0);
    };
    auto change=[&](bool ru) {
        menu(ram,1,4);
        write32(ram,option,ru);
        menu(ram,4,1);
    };
    verify(start);
    change(start);
    assert(updated==0);
    std::vector<unsigned char> before(ram+0x260000,ram+0x280000);
    for (int i=0;i<3;i++) {
        change(!start); verify(!start);
        change(start); verify(start);
        assert(!std::memcmp(ram+0x260000,before.data(),before.size()));
    }
    assert(updated==30);
    // Never overwrite a TIM2 allocation now being used for another object.
    auto &r=tf6_en::live[0];
    std::memset(ram+r.offset,77,r.plane[0].size());
    change(!start);
    assert(updated==34);
    for (unsigned i=0;i<r.plane[0].size();i++) assert(ram[r.offset+i]==77);
}
"""
with tempfile.TemporaryDirectory(dir=base,prefix='language102-') as temp:
    d=Path(temp)
    cpp=d/'language.cpp'
    cpp.write_bytes(runner.encode('ascii'))
    exe=d/'language.exe'
    subprocess.run(['clang++','-std=gnu++20','-O2','-I'+str(gen),'-I'+str(FORK/'runtime/include'),
                    cpp,'-o',exe],check=True)
    with (d/'menu.bin').open('wb') as out:
        out.write((GAME/'disc'/BOOT).read_bytes()[0x160080:0x180080])
        for name,size,fmt,src in catalog():
            if name in ('BOOT_FONT_00','BOOT_FONT_01','BOOT_BUTTON','BOOT_MC','TITLE_MENU_2'):
                raw=unpack(src,size)
                out.write(struct.pack('<I',len(raw))+raw)
    for old,new in [('en','ru'),('ru','en')]:
        subprocess.run([exe,old],cwd=d,check=True)
        require((d/'tf6-language.txt').read_bytes()==(new+'\n').encode(),'Saved language')
    print('PASS repeated EN/RU, restart, strings, spacing, film, five planes and stale allocation')
