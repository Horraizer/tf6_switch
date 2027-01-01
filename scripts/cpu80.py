"""Specialize validated code sequences in the private Switch build copy."""
from pathlib import Path
import re, hashlib
header=Path(__file__).with_name('tf6_cpu.hpp')
loops={
    'unit_0011.cpp':[('00144540',6,5,4),('00144778',8,4,6),('001447A4',7,6,4),
                     ('001447D0',9,6,4),('00144800',7,6,4)],
    'unit_0013.cpp':[('0014C554',8,7,4),('0014C584',8,7,4)],
    'unit_0018.cpp':[('001623DC',6,5,4),('00162488',5,6,4),('001624DC',18,19,4),('00162574',6,5,4)]}
targets=set(loops)|{'unit_0000.cpp','unit_0003.cpp','unit_0005.cpp','tf6_iop.cpp'}

inputs={
    'tf6_iop.cpp':'35afeb53adfad0c57cc67f877bf1fac0dcc45bc42b2187c13a9868c0254b027a',
    'unit_0000.cpp':'7dfc7a08bc2d676067a68004874afa1feb1176b677240ed51a90e8c551da502a',
    'unit_0003.cpp':'8cc20188c6efa4b56ca3fe2aadaa154b5591bd7a795908cb9987d3d5713f96c2',
    'unit_0005.cpp':'dbd999df3d6b9b6a5650766d859a490543cde215f31e10ef34ac39ce3ee37218',
    'unit_0011.cpp':'9626a6892f5a1e1f53814f16343de4e542049c8ff3691a25418372447e26e8fe',
    'unit_0013.cpp':'6ec795d3688b7619b15bc56af0ee3ebe589934f09e17b2c3f3ea5c535eee89eb',
    'unit_0018.cpp':'7cbe1ab00e9f33b4b49b11c905252bf4448cac0c8402ede89dfcc00e315f8f93',
}

def check(ok,key):
    if not ok:raise ValueError('Unexpected TF6 translation '+key)

def copies(s,pc,a,b,n):
    start='L_'+pc+':\n'
    # The digest check below pins instruction order and register allocation.
    i=s.index(start)+len(start)
    body=''.join(s[i:i+1300].splitlines(keepends=True)[:8])
    check(body.count('ld32(')==2 and body.count('st32(')==2 and
          body.endswith('goto L_'+pc+'; } }\n'),pc)
    check(s.count(start+body)==1,pc)
    return s.replace(start+body,start+f'    if (!tf6::cpu::copy64<{a},{b},{n}>(c)) {{\n'+body+'    }\n')

def mark(m):
    # Exact equivalent of the generated loop over every instruction word.
    # Multiple 64-byte lines can share a single bitset word.
    addr,n=int(m[1],16),int(m[2])
    check(addr%4==0 and 0<n<=64 and addr+4*n<=2097152,'IOP range')
    masks={}
    for line in range(addr//64,(addr+4*n-1)//64+1):
        masks[line//64]=masks.get(line//64,0)|(1<<(line%64))
    check({(addr+4*i)//64 for i in range(n)}==
          {k*64+i for k,v in masks.items() for i in range(64) if v>>i&1},'IOP lines')
    return ' '.join(f'code_lines[{k}] |= 0x{v:X}ull;' for k,v in masks.items())

def inject(name,data):
    if name not in targets:return data
    check(hashlib.sha256(data).hexdigest()==inputs[name],name+' input')
    s=data.decode('ascii')
    if name=='tf6_iop.cpp':
        s,n=re.subn(r'mark_code_lines\(code_lines, 0x([0-9A-F]+)u, ([0-9]+)u\);',mark,s)
        check(n==297,'IOP marks')
    elif name in ('unit_0003.cpp','unit_0005.cpp'):
        # COP0 Status is plain storage in the pinned runtime. Keep every
        # interrupt enable call, including pending interrupt delivery.
        check(s.count('mfc0(c, 12u, 0u)')==10,name)
        s=s.replace('mfc0(c, 12u, 0u)','c.cop0[12]')
        check(s.count('set_interrupts(c, false);')=={'unit_0003.cpp': 1, 'unit_0005.cpp': 2}[name],name+' interrupt sites')
        s=s.replace('set_interrupts(c, false);','c.cop0[12] &= ~0x10000u;')
    else:
        s='#include "tf6_cpu.hpp"\n'+s
        if name in loops:
            for args in loops[name]:s=copies(s,*args)
        else:
            # Only these three complete matrix-vector sequences are eligible.
            for flag,count in [(1,2),(0,1)]:
                pattern=(r'^    vu::mulabc4<0>\(c.vu0, 15u, 4u, c.vu0.vf\[8\].*\n'
                         r'(?:    vu::maddabc4<.*\n){2}'
                         rf'    vu::maddbc4<{flag},.*\n')
                def wrap(m):
                    return '    if (!tf6::cpu::transform<%d>(c.vu0)) {\n'%flag+m[0]+'    }\n'
                s,n=re.subn(pattern,wrap,s,flags=re.M)
                check(n==count,'VU0 transform')
    return s.encode('ascii')
