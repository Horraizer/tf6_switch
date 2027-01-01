#pragma once
#include "ps2/system.hpp"
#include "ps2/snapshot.hpp"
#include "ps2/memory.hpp"
#include "ps2/os.hpp"
#include "ps2/tf6_meter.hpp"
#include "iop/mcfs.hpp"
#include <filesystem>
#include <cstdio>
#include <cstring>
#include <vector>

// Only linked to SLPM_550.96. The four calls to the card menu already
// specify load on boot, autosave, manual load or manual save.
namespace tf6::save {
using Bytes = std::vector<std::uint8_t>;
namespace fs = std::filesystem;
constexpr unsigned size = 39520, buffer = 0x9d0090;
constexpr char primary[] = "thunder-force-vi.sav";
constexpr char previous[] = "thunder-force-vi.sav.bak";
constexpr char pending[] = "thunder-force-vi.sav.tmp";
constexpr char old[] = "thunder-force-vi.ps2";
inline bool blocked = false;
inline bool ready = false;
inline Bytes current;

inline bool fail(const char *reason) {
    blocked = true;
    std::fprintf(stderr,"[tf6-save] ERROR %s. Saves locked, original files retained.\n",reason);
    meter::save_error.store(true);
    meter::on.store(true);
    return false;
}

enum class Result { missing, ok, error };
inline Result read(const char *name, Bytes &data, bool card = false) {
    std::error_code ec;
    if (!fs::exists(name,ec)) return ec ? Result::error : Result::missing;
    if (!fs::is_regular_file(name,ec)) return Result::error;
    const auto n = fs::file_size(name,ec);
    if (ec || (card ? n != 8650752 && n != 8388608 : n != size)) return Result::error;
    auto *f = std::fopen(name,"rb");
    if (!f) return Result::error;
    data.resize(n);
    const bool ok = std::fread(data.data(),1,n,f)==n && std::fgetc(f)==EOF && !std::ferror(f);
    return std::fclose(f)==0 && ok ? Result::ok : Result::error;
}

inline Result legacy(Bytes &data) {
    Bytes raw;
    const Result r = read(old,raw,true);
    if (r!=Result::ok) return r;
    if (std::all_of(raw.begin(),raw.end(),[](auto b){return b==255;})) return Result::missing;
    ps2::iop::mcfs::Card card(raw.data(), raw.size());
    std::vector<ps2::iop::mcfs::Entry> list;
    std::string why;
    if (!card.ok() || !card.list("/",list,why)) return Result::error;
    for (const auto &item:list) if (item.name=="BISLPM-55096") {
        return item.folder() && card.read("/BISLPM-55096/BISLPM-55096",data,why) && data.size()==size
            ? Result::ok : Result::error;
    }
    return Result::missing;
}

// Keep the previous complete file until the next successful write.
// A pre-existing invalid save, changed file or I/O error stops further writes.
inline bool commit(const Bytes &data) {
    Bytes prior,check;
    const Result r = read(primary,prior);
    if (r==Result::error || prior!=current) return fail("unexpected save on disk");
    if (r==Result::ok && data==prior) return true;
    std::error_code ec;
    if (fs::exists(pending,ec) || ec) return fail("pending save already exists");
    if (!ps2::os::replace_file(pending,data.data(),data.size()) || read(pending,check)!=Result::ok || check!=data)
        return fail("cannot verify temporary file");
    if (r==Result::ok) {
        if (fs::exists(previous,ec)) {
            if (!fs::is_regular_file(previous,ec) || !fs::remove(previous,ec)) return fail("backup unavailable");
        }
        if (ec) return fail("cannot check backup");
        fs::rename(primary,previous,ec);
        if (ec) return fail("cannot rotate save");
    }
    fs::rename(pending,primary,ec);
    if (ec) {
        if (r==Result::ok) fs::rename(previous,primary,ec);
        return fail("cannot install save");
    }
    if (read(primary,check)!=Result::ok || check!=data) return fail("cannot verify new save");
    current=data;
    return true;
}

// Reuse the game's own compiled reader, writer and integrity check. They
// run synchronously, with a separate register file and the caller's stack.
inline bool call(const ps2::Cpu &caller, void (*fn)(ps2::Cpu &,unsigned,unsigned),unsigned ra,bool verify=false) {
    ps2::Cpu cpu=caller;
    cpu.r[31].d[0]=ra;
    cpu.budget=10000000;
    if (verify) {
        cpu.r[4].d[0]=buffer;
        cpu.r[5].d[0]=size;
    }
    fn(cpu,0,0);
    if (cpu.pc!=ra || cpu.r[29].w[0]!=caller.r[29].w[0]) return fail("game codec did not return");
    return !verify || cpu.r[2].w[0]==1;
}
inline bool valid(const ps2::Cpu &c,const Bytes &data) {
    if (data.size()!=size) return false;
    std::memcpy(ps2::g_ram+buffer,data.data(),size);
    return ps2::ld32(buffer)==size && call(c,gen::f_001E3460,0x1e1c44,true);
}
inline bool store(const ps2::Cpu &c, const char *checkpoint=nullptr) {
    if (blocked || !ready) return false;
    if (!call(c,gen::f_001E3170,0x1e1cf8)) return false;
    const Bytes data(ps2::g_ram+buffer,ps2::g_ram+buffer+size);
    if (!valid(c,data)) return fail("game rejected packed data");
    // Both records passed the original validator. The writer randomizes
    // its last four bytes, so identical payloads should not rotate backups.
    if (checkpoint && current.size()==size && !std::memcmp(current.data(),data.data(),size-4)) {
        std::fprintf(stderr,"[tf6-save] unchanged %s\n",checkpoint);
        return true;
    }
    if (!commit(data)) return false;
    if (checkpoint) {
        std::fprintf(stderr,"[tf6-save] autosaved %s frame=%llu bytes=%u\n",checkpoint,
                     static_cast<unsigned long long>(ps2::frame_count()),size);
        return true;
    }
    ps2::st16(0x3273c8,0);
    std::fprintf(stderr,"[tf6-save] saved %u bytes\n",size);
    return true;
}
// The PS2 menu only requests a save explicitly or after ranking.
// Also commit completed edits and stage results at transitions. No I/O
// during ordinary frames. Preserve the game's scratch buffer and flags.
inline void checkpoint(const ps2::Cpu &c, const char *reason) {
    if (!ready || blocked || ps2::snapshot::speculating() || !ps2::ld32(0x327194)) return;
    const Bytes scratch(ps2::g_ram+buffer,ps2::g_ram+buffer+size);
    // The game writer consumes four draws from the game RNG. Extra
    // checkpoints must not advance the simulation's random sequence.
    constexpr unsigned rng=0x2a0000-16944;
    const auto a=ps2::ld32(rng), b=ps2::ld32(rng+8);
    store(c,reason);
    ps2::st32(rng,a);
    ps2::st32(rng+8,b);
    std::memcpy(ps2::g_ram+buffer,scratch.data(),size);
}
inline void menu(const ps2::Cpu &c, unsigned from, unsigned to) {
    // Game, button, sound and save options returning to the main menu.
    if (from>=4 && from<=7 && to==3) checkpoint(c,"options");
}
inline void scene(const ps2::Cpu &c, unsigned from, unsigned to) {
    // Leave title and attract mode alone. Only save at gameplay boundaries.
    if (((from==5 || from==6) && (to==6 || to==7 || to==8 || to==9 || to==11)) ||
        ((from==7 || from==8 || from==9 || from==10) && to==3))
        checkpoint(c,"progress");
}
inline bool load(const ps2::Cpu &c,bool boot) {
    Bytes data;
    auto r=read(primary,data);
    const char *origin="native";
    if (r==Result::missing && boot) {
        r=read(pending,data);
        if (r==Result::ok && valid(c,data)) {
            std::error_code ec;
            fs::rename(pending,primary,ec);
            if (ec) return fail("pending recovery failed");
            origin="pending";
        } else {
            if (blocked) return false;
            r=read(previous,data);
            if (r==Result::ok) origin="backup";
            else if (r==Result::missing) {
                std::error_code ec;
                if (fs::exists(pending,ec) || ec) return fail("incomplete first save");
                r=legacy(data);
                origin="legacy";
            }
        }
    }
    if (r==Result::missing && boot) {
        ready=true;
        ps2::st32(0x327194,1);  // fresh profile: enable automatic saving
        ps2::st16(0x3273c8,0);
        std::fprintf(stderr,"[tf6-save] new profile\n");
        return store(c);
    }
    if (r!=Result::ok || !valid(c,data)) return fail("invalid or unreadable profile");
    if (!call(c,gen::f_001E2E00,0x1e5cb4)) return false;
    ps2::st16(0x3273c8,0);
    ready=true;
    std::fprintf(stderr,"[tf6-save] auto=%u\n",ps2::ld32(0x327194));
    std::fprintf(stderr,"[tf6-save] loaded %s %u bytes\n",origin,size);
    if (std::strcmp(origin,"legacy")==0 || std::strcmp(origin,"backup")==0) {
        current.clear();
        return commit(data);
    }
    current=data;
    return true;
}

inline void action(ps2::Cpu &c) {
    const auto mode=c.r[4].w[0];
    std::fprintf(stderr,"[tf6-save] request %u\n",mode);
    if (!blocked) {
        if (mode==0 || mode==4) {
            if (load(c,mode==0)) ps2::st8(0x3273cb,0);
        } else if (mode==3 || mode==6) {
            if (store(c) && mode==6) ps2::st8(0x3273ca,0);
        } else fail("unknown card operation");
    }
    ps2::st8(0x9db84c,0);
    c.r[2].d[0]=0;
    c.pc=c.r[31].w[0];
}
}
