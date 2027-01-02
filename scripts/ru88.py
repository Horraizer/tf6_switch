"""Native menu text, in the private generated unit. All inputs stay read-only."""
import json,re
from pathlib import Path
ru=json.loads(Path(__file__).with_name('ru88.json').read_text('ascii'))
slots='"#$&\'()*,;<=>@[\\]^_!'
mapping=dict(zip(ru['shared'],'ABEKMHOPCTYX'))
mapping.update(zip(ru['font'],slots,strict=True))
# The native menus have no hard signs. Use that slot for Cyrillic U,
# preserving the Latin Y used for ship names and player initials.
mapping['\u0423']=mapping.pop('\u042a')
def encode(t):
    return ''.join(mapping.get(c,c) for c in t).encode('ascii')
def literal(data):
    return '"'+''.join('\\%03o'%i for i in data)+'"'
def menu(b):
    code=['#pragma once','#include "ps2/memory.hpp"','#include "ps2/tf6_locale.hpp"',
          'namespace tf6::locale {','inline void strings(unsigned char *ram,bool ru) {',
          '    std::strcpy(reinterpret_cast<char*>(ram+option+8),ru?'+literal(encode(ru['label']))+':"LANGUAGE");',
          '    std::strcpy(reinterpret_cast<char*>(ram+option+64),ru?'+literal(encode(ru['lang']))+':"RUSSIAN");']
    # The original seven-letter cells cannot hold full Russian verbs.
    for i,(address,title) in enumerate(zip([0x2609f0,0x260a18],ru['fullSave'],strict=True)):
        offset=80+i*20
        data=encode(title)+b'\0'
        assert len(data)<=20
        assert int.from_bytes(b[address-0xfff80:address-0xfff80+4],'little')==0x27a868+i*8
        code.append('    { std::memcpy(ram+option+%d,%s,%d); write32(ram,0x%x,ru?option+%d:0x%x); }'%(offset,literal(data),len(data),address,offset,0x27a868+i*8))
    default=encode('\u041f\u041e \u0423\u041c\u041e\u041b\u0427\u0410\u041d\u0418\u042e')+b'\0'
    assert len(encode(ru['label']))<16 and len(default)<=24
    assert int.from_bytes(b[0x260558-0xfff80:0x26055c-0xfff80],'little')==0x27a7d8
    code.append('    { std::memcpy(ram+option+24,%s,%d); write32(ram,0x260558,ru?option+24:0x27a7d8); }'%(literal(default),len(default)))
    # Increase line spacing in the two short option lists. The table stores
    # x, base y and the value column in separate fields.
    for base,indices in [(0x2604e0,(0,1,2,3,5)),(0x2609f0,(0,1,2,4))]:
        for index in indices:
            row=base+40*index
            language=row==0x260530
            original=b[row-0xfff80:row-0xfff80+40]
            assert language or int.from_bytes(original[8:12],'little')==110
            code.append('    write32(ram,0x%x,ru?%d:110);'%(row+8,116+index*6))
            if row in (0x2604e0,0x260508,0x260530,0x260a40):
                kind=3 if language else int.from_bytes(original[22:24],'little')
                en=0x301b4 if language else int.from_bytes(original[20:24],'little')
                code.append('    write32(ram,0x%x,ru?0x%x:0x%x);'%(row+20,(kind<<16)|435,en))
    found=set()
    for lo,hi in [(0x179d40,0x179dc8),(0x17a318,0x17a940),(0x17b760,0x17b930),(0x17f0b0,0x17f0d8)]:
        for m in re.compile(rb'[ -~]{2,}').finditer(b,lo,hi):
            key=m[0].decode('ascii')
            if key not in ru['menu']:continue
            found.add(key)
            data=encode(ru['menu'][key])+b'\0'
            limit=m.end()+1
            while limit%8 and not b[limit]:limit+=1
            if len(data)>limit-m.start():raise ValueError((key,len(data),limit-m.start()))
            assert re.findall(rb'%0?\d*d',m[0])==re.findall(rb'%0?\d*d',data)
            width=max(len(data),len(m[0])+1)
            code.append('    std::memcpy(ram+0x%x,ru?%s:%s,%d); // %s'%(
                m.start()+0xfff80,literal(data.ljust(width,b'\0')),literal(b[m.start():m.start()+width]),width,key))
    assert found==set(ru['menu']),set(ru['menu'])-found
    return code+['}','}']
