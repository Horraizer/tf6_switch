#include "ps2/tf6_caption.hpp"
#include "ps2/tf6_film.hpp"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <iterator>

using namespace tf6;
static void glyphs(const char *s, unsigned width) {
    assert(s && *s);
    unsigned n=0;
    for(;*s;++s) {
        if(*s=='|') { n=0; continue; }
        assert(++n<=width);
        assert(*s==' ' || film::bitmap(*s));
    }
}
int main(int argc,char **argv) {
    assert(argc==2);
    const bool ru=std::strcmp(argv[1],"ru")==0;
    assert(locale::russian()==ru);
    auto check=[ru](const char *s) {
        if(!s)return;
        const auto *t=locale::translate(s);
        assert((std::strcmp(s,t)!=0)==ru);
        glyphs(t,47);
    };
    for(auto &l:film::bend)check(l.text);
    for(auto &l:film::nend)check(l.text);
    for(auto &l:film::radio)check(l.text);
    for(auto *s:film::credits)check(s);
    check(film::card(film::good1,149000).text);
    static_assert(std::size(locale::captions)==16 && std::size(locale::captionsEn)==16);
    unsigned char h[40]={0x80,0,0,36,3,18,4,1,0,0,0x5d,0xc0};
    std::memcpy(h+34,"(c)CRI",6);
    unsigned seen=0;
    for(unsigned n=32;n<=240000;n+=32) {
        for(unsigned i=0;i<4;++i)h[15-i]=static_cast<unsigned char>(n>>(8*i));
        const unsigned id=caption::cue(h);
        if(!id)continue;
        assert(id<=16 && !(seen&(1u<<id)));
        seen|=1u<<id;
        glyphs(ru?locale::captions[id-1]:locale::captionsEn[id-1],36);
        caption::play(h,0);
        assert(caption::pending.exchange(0)==id);
        h[39]=0;
        assert(!caption::cue(h));
        h[39]='I';
    }
    assert(seen==0x1fffeu);
    caption::play(h,0x2000000-39);
    assert(!caption::pending.load());
    std::printf("%s film and cue coverage passed\n",argv[1]);
}
