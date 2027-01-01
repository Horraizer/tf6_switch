"""Compare the partial IOP path with the one-instruction interpreter."""
import os, re, subprocess as sp, sys, struct, hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
art=root/'artifacts'
fork=root/'upstream/switch'
src=fork/'runtime/src'
b=fork/'build/tf6-vk'
tag=sys.argv[1] if len(sys.argv)==2 else ''
if not re.fullmatch(r'r84-[a-z0-9-]+',tag):raise SystemExit('Use a fresh r84-... output name')
d=art/tag
d.mkdir()
env={k:v for k,v in os.environ.items() if not k.startswith(('PS2_','TF6_'))}
env['PATH']=str(art/'llvm-mingw-20260908-ucrt-x86_64/bin')+os.pathsep+str(b)+os.pathsep+env['PATH']
data=(fork/'generated/tf6/tf6_iop.cpp').read_text('ascii')
words=[]
for i in (58,60,62,64):
    s=data.split('kWords_%d[64] = {'%i,1)[1].split('};',1)[0]
    words.extend(int(x,16) for x in re.findall(r'0x([0-9A-F]+)u',s))
if len(words)!=256:raise RuntimeError('Unexpected input length')
(d/'input.bin').write_bytes(struct.pack('<248I',*words[:248]))
cmd=[art/'llvm-mingw-20260908-ucrt-x86_64/bin/clang++.exe','-O3','-std=gnu++20','-mavx2','-ffp-contract=off','-DPS2_GPU','-DPS2_VULKAN',
     *['-I'+str(p) for p in (fork/'runtime/include',src,src/'iop')],
     root/'scripts/iop84_test.cpp',b/'probe.obj',b/'libps2runtime.a','-lsynchronization','-lws2_32','-o',d/'test.exe']
sp.run(cmd,env=env,cwd=d,check=True)
results=[]
for mode in ('0','1'):
    w=d/mode
    w.mkdir()
    env['PS2_IOP_BLOCKS']=mode
    r=sp.run([d/'test.exe',d/'input.bin'],env=env,cwd=w,stdout=sp.PIPE,stderr=sp.STDOUT,timeout=45)
    print(mode,r.stdout.decode('ascii',errors='replace')[-300:],flush=True)
    r.check_returncode()
    trace=(w/'trace.bin').read_bytes()
    if len(trace)<=1000000 or b'cases=' not in r.stdout:raise RuntimeError('Incomplete IOP trace')
    results.append(hashlib.sha256(trace).hexdigest())
if results[0]!=results[1]:raise RuntimeError('IOP mismatch '+str(results))
print('PASS identical CPU and RAM',results[0])
