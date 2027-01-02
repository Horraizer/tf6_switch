#include "ps2/tf6_film.hpp"
#include <cassert>
#include <vector>
#include <string>
#include <iostream>
#include <fcntl.h>
#include <io.h>
#include <fstream>

using namespace tf6::film;
int main(int argc,char** argv) {
    assert(argc==3);
    _setmode(_fileno(stdin),_O_BINARY);
    std::string name=argv[1];
    const Movie *film=nullptr;
    for(auto &m:movies) if(name==m.file) film=&m;
    assert(film);
    const unsigned rows=film->blocks/20,height=rows*16;
    const unsigned frames=static_cast<unsigned>(std::stoi(argv[2]));
    static Stream col;
    unsigned char raw[384]{},dst[1024]{},dst16[512]{};
    stream.open(film->sector,film->bytes+1,film->file);
    assert(!stream.film);
    for(auto s:{"DEMO.SFD","START.SFD","CHANGE.SFD"}) {
        stream.open(film->sector,film->bytes,s);
        assert(!stream.film);
    }
    stream.open(film->sector,film->bytes,film->file);
    col.open(film->sector,film->bytes,film->file);
    stream.begin(10,false);
    assert(!stream.frame && !stream.copy(raw,dst,4,false));
    std::vector<unsigned char> picture(320*height*3);
    unsigned t=0, detected=0, changes=0;
    auto old=stream.screen.area;
    for(;std::fread(picture.data(),1,picture.size(),stdin)==picture.size();++t) {
        stream.begin(film->blocks,false);
        col.begin(film->blocks,true);
        Card c=stream.screen.area;
        assert(c.bottom<=rows && c.right<=20 && c.left<c.right);
        if(c.text) {
            unsigned width=0,count=1;
            for(auto p=c.text;*p;++p) {
                if(*p=='|') { width=0; ++count; continue; }
                assert(*p==' ' || bitmap(*p));
                width+=6;
                assert(width<=16*(c.right-c.left));
            }
            assert(((count-1)*11+7)*(rows==25?2:1)<=(c.bottom-c.top)*16);
        }
        const bool sample=(t%30==0 && t/30<160);
        {
            if(old.text!=c.text) ++changes;
            old=c;
            bool full=detected!=0;
            for(unsigned k=0;k<film->blocks;++k) {
                auto fetch=[&](unsigned x,unsigned y) {
                    for(unsigned j=0;j<16;++j) for(unsigned i=0;i<16;++i)
                        raw[j*16+i]=picture[((y*16+j)*320+x*16+i)*3+1];
                };
                unsigned x=k%20,y=k/20;
                if(!full) fetch(x,y);
                bool write=stream.copy(raw,dst,film->blocks-k,false);
                unsigned dest=full?x*rows+y:k;
                if(!full) fetch(k/rows,k%rows);
                bool low=col.copy(raw,dst16,film->blocks-dest,true);
                if(!full) continue;
                assert(write==low);
                if(!write)continue;
                if(film->id==bad)assert(y>=18);
                if(film->id>=good0 && film->id<=good3)assert(y>=17);
                if(film->id==normal && t<3600)assert(y>=10);
                for(unsigned j=0;j<16;++j) for(unsigned i=0;i<16;++i) {
                    auto pixel=(j*16+i)*4;
                    auto q=&picture[((y*16+j)*320+x*16+i)*3];
                    assert(dst[pixel+3]==128);
                    for(unsigned component=0;component<3;++component)
                        q[component]=dst[pixel+component];
                    unsigned packed=dst16[pixel/2]+256*dst16[pixel/2+1];
                    assert(packed==(32768u+(q[0]>>3)+((q[1]>>3)<<5)+((q[2]>>3)<<10)));
                }
            }
            if(!detected && stream.order.vote>=4 && col.order.vote<=-4) detected=t+1;
            if(sample) {
                std::ofstream f(name+"-"+std::to_string(t/30)+".ppm",std::ios::binary);
                f<<"P6\n320 "<<height<<"\n255\n";
                f.write(reinterpret_cast<const char*>(picture.data()),picture.size());
                assert(f);
            }
        }
    }
    std::cout<<name<<" pictures "<<t<<" order "<<detected<<" cues "<<changes<<" blocks "<<stream.patched<<std::endl;
    assert(t==frames && detected && stream.patched && changes>1);
    stream.open(0,0,"DEMO.SFD");
    stream.begin(film->blocks,false);
    assert(!stream.film && !stream.blocks && !stream.copy(raw,dst,1,false));
    return 0;
}
