"""Check the three shared textures, including the packed localized pages."""
from r4 import catalog,unpack,patch_texture,pack,require,font89
import r4
seen={}
def observe(original):
    def wrap(*args):
        seen.setdefault(name,[]).append(args[2])
        return original(*args)
    return wrap
r4.label=observe(r4.label)
font89.label=observe(font89.label)
targets={'GAME_START_D','GAME_SIGNAL_DANGER','GAME_CLEAR_2'}
for name,size,fmt,src in catalog():
    if name not in targets:continue
    raw=unpack(src,size)
    new=patch_texture(name,raw,True)
    pack(raw[64:64+len(new)],new)
require(set(seen)==targets,'Missing common texture')
expected='\u0411\u041e\u0415\u0412\u0410\u042f \u041e\u041f\u0415\u0420\u0410\u0426\u0418\u042f'
require(all(any(expected in t for t in v) for v in seen.values()),'Missing shared operation caption')
bad=[k for k,v in seen.items() if any('3' in t for t in v)]
require(not bad,'Fixed operation 3 on shared textures: '+str(bad))
print('PASS start, warning and clear pages')
