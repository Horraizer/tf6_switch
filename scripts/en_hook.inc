// After GGX expansion, before the game uploads the texture. Do nothing for
// non-texture resources and unknown revisions, even at the same dimensions.
inline void apply(unsigned dest, unsigned bytes) {
    dest &= 0x1fffffff;
    if (dest >= ps2::kRamSize || bytes < 64 || bytes > ps2::kRamSize - dest) return;
    auto *raw = ps2::g_ram + dest;
    if (std::memcmp(raw, "TIM2", 4)) return;
    tf6::locale::init();
    const bool ru=tf6::locale::russian();
    unsigned hash = 0;
    for (const Page &p : pages) {
        if (p.size != bytes || (p.language<2 && p.language!=unsigned(ru))) continue;
        if (!hash) {
            hash = 2166136261u;
            for (unsigned i = 0; i < bytes; ++i) hash = (hash ^ raw[i]) * 16777619u;
        }
        if (p.hash != hash) continue;
        unsigned j = 64;
        for (auto i = p.begin; i < p.end; i += 4) {
            j += runs[i] + 256u * runs[i + 1];
            const unsigned len = runs[i + 2];
            if (j > bytes || bytes - j < len) return;
            std::memset(raw + j, runs[i + 3], len);
            j += len;
        }
        static const bool log = std::getenv("TF6_COUNTS") != nullptr;
        if (log) std::fprintf(stderr, "[en] %s\n", p.name);
        return;
    }
}
} // namespace tf6_en
