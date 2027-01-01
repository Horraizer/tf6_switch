"""Install the save hook only in the build copy of the pinned TF6 sources."""
from pathlib import Path

header=Path(__file__).with_name('tf6_save.hpp')
def inject(name,data):
    if name=='unit_0019.cpp':
        anchor=b'L_00165F1C:\n    set32(c.r[5], ld32((c.r[18].w[0])));'
        if data.count(anchor)!=1:raise ValueError('Unknown ADX start')
        return b'#include "ps2/tf6_caption.hpp"\n'+data.replace(anchor,anchor+b'\n    tf6::caption::play(ps2::g_ram,c.r[5].w[0]);')
    if name not in ('unit_0014.cpp','unit_0030.cpp','unit_0038.cpp','unit_003A.cpp'):return data
    s=data.decode('ascii')
    if name!='unit_0038.cpp':
        s=s.replace('#include "units.hpp"','#include "units.hpp"\n#include "tf6_save.hpp"')
    if name=='unit_0014.cpp':
        scene='L_001512F0:\n'
        if s.count(scene)!=1:raise ValueError('Unexpected scene transition')
        s=s.replace(scene,scene+'''    if (c.r[4].w[0]==0x32b4a0 && tf6_native_save())
        tf6::save::scene(c,ld8(0x32b4a4),ld8(0x32b4a5));
''')
        a='L_00151548:\n'
        # Change only the scheduled transition from SC_BOOT to SC_PRO.
        b=a+"""    if (tf6_native_save() && ld8(0x32b4a4)==1 && ld8(0x32b4a5)==2) {
        const char *quick=std::getenv("TF6_QUICK");
        if (quick && std::strcmp(quick,"1")==0) st8(0x32b4a5,3);
    }
"""
    elif name=='unit_0030.cpp':
        s='#include "ps2/tf6_locale.hpp"\n'+s
        # The left cursor uses the first row's origin, unlike the text and
        # value arrows, which read each row. Follow the localized pitch.
        cursor='    set32(c.r[4], c.r[4].w[0] << 4);'
        if s.count(cursor)!=1:raise ValueError('Unexpected menu cursor')
        s=s.replace(cursor,'''    if ((c.r[7].w[0]==0x2604e0u || c.r[7].w[0]==0x2609f0u) &&
        tf6::locale::installed && tf6::locale::russian()) {
        set32(c.r[4],c.r[4].w[0]*22u);
    } else set32(c.r[4], c.r[4].w[0] << 4);''')
        a='L_001C2358:\n'
        b=a+'''    if(ld8(0x32b4a4)==3) tf6::locale::menu(ps2::g_ram,ld8(0x9ce2c9),c.r[17].w[0]&255u);
    if (tf6_native_save() && ld8(0x32b4a4)==3)
        tf6::save::menu(c,ld8(0x9ce2c9),c.r[17].w[0]&255u);
'''
    elif name=='unit_0038.cpp':
        # Preserve reset of the caller's bookkeeping. Omit libmc registration.
        a='    { c.r[31].sd[0] = static_cast<std::int32_t>(0x001E2920u);'
        b='    if (tf6_native_save()) goto L_001E2920;\n'+a
    else:
        a='L_001E8750:\n'
        b=a+'    if (tf6_native_save()) { tf6::save::action(c); return; }\n'
    if s.count(a)!=1:raise ValueError('Unexpected TF6 save entry '+name)
    return ("""#include <cstdlib>
#include <cstring>
static bool tf6_native_save() {
    const char *v=std::getenv("TF6_SAVE");
    return v && std::strcmp(v,"1")==0;
}
"""+s.replace(a,b)).encode('ascii')
