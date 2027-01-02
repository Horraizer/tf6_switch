"""Accelerate integer PCM loops in the private, pinned IOP translation."""
import hashlib,re
from pathlib import Path
header=Path(__file__).with_name('tf6_iop.hpp')

def inject(name,data):
    if name!='tf6_iop.cpp':return data
    if hashlib.sha256(data).hexdigest()!='4538b4f1116361b4a1be3da0e86ea508f25109da61fbdd79baf589cf94ed5987':
        raise ValueError('Unexpected IOP input after line packing')
    groups=data.decode('ascii').split('namespace group_')
    for group,entry,chain,cost,exit_id,mix in [
            (1,58,[60,62,64,66],262,67,True),
            (3,92,[93,94],178,95,False)]:
        s=groups[group]
        checks=[]
        marks=[]
        for idx in chain:
            guard=s.split(f'\nV_{idx}:\n')[1].split(f'  goto L_{idx};')[0]
            call=re.search(r'check_words\(ram \+ 0x[0-9A-F]+u, kWords_\d+, \d+u\)',guard)[0]
            mask=re.search(r'code_lines\[\d+\] \|= 0x[0-9A-F]+ull;',guard)[0]
            checks.append(f'(g_valid_epoch[{idx}]==cur_epoch || {call})')
            marks.append(f'    {mask} g_valid_epoch[{idx}]=cur_epoch;')
        # Check the complete chain before its first store. Match the normal
        # epoch updates. Failed checks leave all slow-path state untouched.
        guard=' &&\n      '.join(checks)
        marks='\n'.join(marks)
        flag='true' if mix else 'false'
        repeat='r[9] != r[0]' if mix else 'static_cast<std::int32_t>(r[9]) > 0'
        size=cost*4
        code=f"""  if (budget>={cost} && !watching &&
      tf6::pcm::ready<{flag}>(r,code_lines) &&
      {guard}) {{
{marks}
    tf6::pcm::apply<{flag}>(r,ram,hi,lo);
    budget-={cost};
    if ({repeat}) goto V_{entry};
    base+={size}u;
    goto V_{exit_id};
  }}
"""
        key=f'\nL_{entry}:\n'
        if s.count(key)!=1:raise ValueError('Missing PCM loop')
        if mix:
            # The first three 64-instruction sections each commit eight
            # samples. Stop at the same validation and budget boundaries.
            for idx,off in [(58,0),(60,8),(62,16)]:
                prefix=f"""  if (!watching && tf6::pcm::ready<true>(r,code_lines)) {{
    tf6::pcm::mix<8,{off}>(r,ram,hi,lo);
    budget-=64;
    base+=256u;
    goto V_{idx+2};
  }}
"""
                if idx==58:code+=prefix
                else:
                    label=f'\nL_{idx}:\n'
                    if s.count(label)!=1:raise ValueError('Missing PCM section')
                    s=s.replace(label,label+prefix)
        groups[group]=s.replace(key,key+code)
    # R92: fuse two additional ADX paths only after every original code
    # check passes. Publish code marks only after the fast path succeeds.
    for entry,stop,cost,call,tail in [
        (46,50,198,'first_voice(r,ram,hi,lo,code_lines)',
         'if (r[8]) goto V_46; base+=792u; ctx->budget=budget; ctx->next=base; ctx->after=base+4u; return 0;'),
        (68,96,97,'narrow_voice(r,ram,code_lines)',
         'base+=0x264u; ctx->budget=budget; ctx->next=base; ctx->after=base+4u; return 0;')]:
        s=groups[1]
        checks=[]
        marks=[]
        for idx in range(entry+1,stop):
            guard=s.split(f'\nV_{idx}:\n')[1].split(f'  goto L_{idx};')[0]
            check=re.search(r'check_words\(ram \+ 0x[0-9A-F]+u, kWords_\d+, \d+u\)',guard)[0]
            mask=re.search(r'code_lines\[\d+\] \|= 0x[0-9A-F]+ull;',guard)[0]
            checks.append(f'(g_valid_epoch[{idx}]==cur_epoch || {check})')
            marks.append(f'    {mask} g_valid_epoch[{idx}]=cur_epoch;')
        key=f'\nL_{entry}:\n'
        if s.count(key)!=1:raise ValueError('Missing ADX conversion')
        code=f'  if (budget>={cost} && !watching &&\n      '+' &&\n      '.join(checks)
        code+=f' &&\n      tf6::pcm::{call}) {{\n'+'\n'.join(marks)
        code+=f'\n    budget-={cost};\n    {tail}\n  }}\n'
        groups[1]=s.replace(key,key+code)
    return b'#include "tf6_iop.hpp"\n'+'namespace group_'.join(groups).encode('ascii')
