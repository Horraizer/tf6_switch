"""Install the save hook only in the build copy of the pinned TF6 sources."""
from pathlib import Path

header=Path(__file__).with_name('tf6_save.hpp')
def inject(name,data):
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
        a='L_001C2358:\n'
        b=a+'''    if (tf6_native_save() && ld8(0x32b4a4)==3)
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
