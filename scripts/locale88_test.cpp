#include "ps2/tf6_caption.hpp"
#include "ps2/tf6_film.hpp"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <iterator>

using namespace tf6;
static void check_glyphs(const char *s, unsigned width) {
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
        check_glyphs(t,47);
    };
    for(auto &l:film::bend)check(l.text);
    for(auto &l:film::nend)check(l.text);
    for(auto &l:film::radio)check(l.text);
    for(auto *s:film::credits)check(s);
    check(film::card(film::good1,149000).text);
    using namespace film;
    assert(!std::strcmp(radio[1].text,"This is Major Carol T. Mars."));
    assert(!std::strcmp(radio[15].text,radio[1].text));
    auto match=[](Id id,unsigned ms,const char *line) {
        auto actual=card(id,ms).text;
        assert(line ? actual && !std::strcmp(actual,line) : !actual);
    };
    for(auto id:{good0,good1,good2,good3}) {
        match(id,10000,radio[1].text);
        match(id,43900,nullptr);
    }
    for(auto id:{good0,good2}) {
        unsigned hail=id==good0?47300:44500;
        unsigned name=id==good0?57500:51400;
        unsigned end=id==good0?62000:56800;
        match(id,hail-1,nullptr);
        match(id,hail,radio[0].text);
        match(id,name-1,radio[0].text);
        match(id,name,radio[1].text);
        match(id,end-1,radio[1].text);
        match(id,end,nullptr);
        match(id,65000,nullptr);
    }
    for(auto id:{good1,good3}) {
        match(id,58000,radio[6].text);
        match(id,136000,radio[1].text);
    }
    static_assert(std::size(locale::captions)==6 && std::size(locale::captionsEn)==6);
    unsigned char h[40]={0x80,0,0,36,3,18,4,1,0,0,0x5d,0xc0};
    std::memcpy(h+34,"(c)CRI",6);
    unsigned seen=0;
    for(unsigned n=32;n<=240000;n+=32) {
        for(unsigned i=0;i<4;++i)h[15-i]=static_cast<unsigned char>(n>>(8*i));
        const unsigned id=caption::cue(h);
        if(!id)continue;
        assert(id<=6 && !(seen&(1u<<id)));
        seen|=1u<<id;
        check_glyphs(ru?locale::captions[id-1]:locale::captionsEn[id-1],36);
        caption::play(h,0);
        assert(caption::pending.exchange(0)==id);
        h[39]=0;
        assert(!caption::cue(h));
        h[39]='I';
    }
    assert(seen==0x7eu);
    caption::play(h,0x2000000-39);
    assert(!caption::pending.load());
    std::printf("%s film and cue coverage passed\n",argv[1]);
}
