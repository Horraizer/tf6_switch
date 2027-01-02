// Keep only the five BOOT/TITLE planes that survive Game Setting.
// All other textures are regenerated when their own scene loads.
struct Resident {
    unsigned offset=0;
    std::vector<unsigned char> plane[2];
};
static Resident live[5];

inline void decode(unsigned char *raw,unsigned bytes,const Page &p) {
    unsigned j=64;
    for (unsigned i=p.begin;i<p.end;) {
        if (p.end-i<4) return;
        unsigned short skip,token;
        std::memcpy(&skip,runs+i,2);
        std::memcpy(&token,runs+i+2,2);
        i+=4;
        j+=skip;
        const unsigned len=token&32767u;
        const bool fill = token & 32768u;
        const unsigned payload=fill?1u:len;
        if (j>bytes || len>bytes-j || payload>p.end-i) return;
        if (fill) std::memset(raw+j,runs[i],len);
        else std::memcpy(raw+j,runs+i,len);
        j+=len;
        i+=payload;
    }
}
static void change(unsigned char *ram,bool ru) {
    tf6::locale::strings(ram,ru);
    for (auto &r:live) {
        if (!r.offset) continue;
        auto *dst=ram+r.offset;
        const auto &before=r.plane[!ru], &after=r.plane[ru];
        // A scene may have already recycled this buffer.
        if (std::memcmp(dst,before.data(),before.size())==0) {
            ps2::gs::refresh_page(before.data(),after.data(),unsigned(after.size()));
            std::memcpy(dst,after.data(),after.size());
        }
    }
}
inline void apply(unsigned dest,unsigned bytes) {
    dest &= 0x1fffffff;
    if (dest>=ps2::kRamSize || bytes<64 || bytes>ps2::kRamSize-dest) return;
    auto *raw=ps2::g_ram+dest;
    if (std::memcmp(raw,"TIM2",4)) return;
    if (!tf6::locale::installed && !std::memcmp(ps2::g_ram+0x27a760,"GAME SETTING",13))
        tf6::locale::install(ps2::g_ram,change);
    const bool ru=tf6::locale::russian();
    unsigned hash=0;
    for (const Page &p:pages) {
        if (p.size!=bytes) continue;
        const bool resident=!std::strncmp(p.name,"BOOT_",5) ||
                            !std::strcmp(p.name,"TITLE_MENU_2");
        if (!resident && p.language!=unsigned(ru)) continue;
        if (!hash) {
            hash=2166136261u;
            for (unsigned i=0;i<bytes;i++) hash=(hash^raw[i])*16777619u;
        }
        if (p.hash!=hash) continue;
        if (resident) {
            const unsigned index=!std::strcmp(p.name,"BOOT_FONT_00")?0:
                !std::strcmp(p.name,"BOOT_FONT_01")?1:!std::strcmp(p.name,"BOOT_BUTTON")?2:
                !std::strcmp(p.name,"BOOT_MC")?3:4;
            auto &r=live[index];
            unsigned n;
            std::memcpy(&n,raw+24,4);
            if (!n || n>bytes-64) return;
            r.offset=dest+64;
            if (r.plane[0].empty()) {
                for (unsigned lang=0;lang<2;lang++) {
                    r.plane[lang].assign(raw+64,raw+64+n);
                    for (const Page &q:pages) if (q.size==bytes && q.hash==hash && q.language==lang) {
                        decode(raw,bytes,q);
                        std::swap_ranges(raw+64,raw+64+n,r.plane[lang].begin());
                        break;
                    }
                }
                ps2::gs::watch_page(index,r.plane[0].data(),r.plane[1].data(),n);
            }
            if (r.plane[ru].size()!=n) return;
            std::memcpy(raw+64,r.plane[ru].data(),n);
        } else decode(raw,bytes,p);
        static const bool log=std::getenv("TF6_COUNTS")!=nullptr;
        if (log) std::fprintf(stderr,"[en] %s\n",p.name);
        return;
    }
}
} // namespace tf6_en
