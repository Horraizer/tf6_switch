"""Rebuild the host probes in an empty directory. No game execution."""
from translate import ROOT,FORK,require
import os,subprocess as sp,sys

art=ROOT/'artifacts'
name=sys.argv[1]
d=art/name
require(name.isascii() and name.startswith('r79-') and d.parent==art,'Fresh r79- output directory required')
d.mkdir()
tool=art/'llvm-mingw-20260908-ucrt-x86_64/bin'
env={k:v for k,v in os.environ.items() if not k.startswith(('PS2_','TF6_'))}
env.update(PATH=str(tool)+os.pathsep+env['PATH'],PS2_GS='cpu',TF6_TEST_TABLES=str(d/'tables.bin'))
build=FORK/'build/tf6-vk'
vk=FORK/'runtime/src/gs/gpu/vk'
includes=[FORK,FORK/'runtime/src',FORK/'runtime/include',vk/'include',vk,art/'portlibs/switch/include']
sp.run([tool/'clang++.exe','-std=gnu++20','-mavx2','-O3','-ffp-contract=off','-DPS2_GPU','-DPS2_VULKAN',
        *['-I'+str(p) for p in includes],ROOT/'scripts/gs79_test.cpp',build/'probe.obj',build/'libps2runtime.a',
        '-lsynchronization','-lws2_32','-o',d/'gs.exe'],cwd=d,env=env,check=True)
out=sp.check_output([d/'gs.exe'],cwd=d,env=env)
print(out.decode('ascii'),flush=True)
require(b'PASS swizzle' in out and out.count(b'CPU ids=')==6,'Host regression')
(d/'checks.txt').write_bytes(out)
