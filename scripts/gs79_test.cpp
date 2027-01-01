// Standalone host test of the same cache layout, identity updates and command encoder.
#include "gs/gs.hpp"
#include "gs/gpu/gpu.cpp"
#include <cassert>
#include <random>
#include <chrono>
namespace ps2::gs::gpu {
void run79() {
    ps2::gs::init();
    swizzle_tables(g_swizzle);
    std::mt19937 rng(790);
    unsigned checks=0;
    for (unsigned w : {128u,256u,384u,512u,1024u,2048u}) {
        for (unsigned h : {64u,128u,256u,512u}) {
            const unsigned n=w*h;
            Image im;
            im.dbp=16384-n/256;
            im.dbw=w/64;
            im.rrw=w;
            im.dpsm=19;
            im.total=n;
            im.bpp=8;
            assert(page_width(im,n,0)==w);
            for (int i=0;i<10;++i) {
                Image t=im;
                switch(i) {
                case 0:t.dbp++;break;
                case 1:t.dbw++;break;
                case 2:t.dpsm=20;break;
                case 3:t.dsax=1;break;
                case 4:t.dsay=1;break;
                case 5:t.rrw-=64;break;
                case 6:t.done=128;break;
                case 7:t.bpp=4;break;
                case 8:t.total+=128;break;
                }
                assert(!page_width(t,n,i==9?4:0));
            }
            assert(!page_width(im,n-1,0));
            std::vector<unsigned char> in(n);
            for(auto &b:in)b=rng();
            std::vector<unsigned> out(n/4+2,0x55555555u);
            pack_pages(in.data(),w,n,out.data()+1);
            assert(out.front()==0x55555555u && out.back()==0x55555555u);
            const auto *bytes=reinterpret_cast<const unsigned char*>(out.data()+1);
            std::uint32_t fmt[5];
            fmt_words(19,im.dbp,w/64,fmt);
            for (unsigned y=0;y<h;++y) for (unsigned x=0;x<w;++x) {
                const auto pos=word_at(fmt,x,y)*4+(g_swizzle[fmt[2]+(y%64)*128+x%128]&3);
                assert(bytes[pos-im.dbp*256]==in[y*w+x]);
            }
            unsigned q[12]={im.dbp,w/64,19,0,0,w,0,n,23,0,0x80000008,0};
            for (int it=0;it<6;++it) {
                q[0]=it<3?rng()%(16385-n/256):135;
                if(it==5)stamp_pages({0,4194304},true);
                auto init=g_id;
                g_tf6_ids=false;
                bool changed=id_upload(q,125);
                auto correct=g_id;
                g_id=init;
                g_tf6_ids=true;
                assert(id_upload(q,125)==changed);
                assert(g_id.seq==correct.seq);
                assert(!memcmp(g_id.block,correct.block,sizeof g_id.block));
                assert(!memcmp(g_id.block_seq,correct.block_seq,sizeof g_id.block_seq));
                assert(!memcmp(g_id.touched,correct.touched,sizeof g_id.touched));
                assert(!memcmp(g_id.block_write,correct.block_write,sizeof g_id.block_write));
            }
            checks+=n;
        }
    }
    std::printf("PASS swizzle, bounds, partial transfers and identity equivalence %u texels\n",checks);
    unsigned q[12]={14418,8,19,0,0,512,0,262144,23,0,0x80000008,0};
    for (int rep=0;rep<6;++rep) {
        g_tf6_ids=rep%2;
        const auto t=std::chrono::steady_clock::now();
        unsigned changes=0;
        for(unsigned i=0;i<16000;++i) {
            q[0]=13442+(i%3)*800;
            changes+=id_upload(q,i%17);
        }
        const auto end=std::chrono::steady_clock::now();
        assert(changes==16000 && g_id.block[13442]);
        std::printf("CPU ids=%d us=%lld\n",int(g_tf6_ids),(long long)std::chrono::duration_cast<std::chrono::microseconds>(end-t).count());
    }
}
}
int main(){ps2::gs::gpu::run79();}
