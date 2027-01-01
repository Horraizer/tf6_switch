import subprocess as sp,os
from pathlib import Path
import re,sys
home=Path(__file__).resolve().parents[1]
tag=sys.argv[1] if len(sys.argv)==2 else ''
if not re.fullmatch(r'r80-[A-Za-z0-9_-]+',tag):raise SystemExit('Expected a new r80-... check name')
d=home/'artifacts'/tag; d.mkdir()
src=home/'scripts'
fork=home/'upstream/switch'
b=fork/'build/tf6-vk'
t=home/'artifacts/llvm-mingw-20260908-ucrt-x86_64/bin'
env=dict(os.environ)
env['PATH']=str(t)+os.pathsep+str(b)+os.pathsep+env['PATH']
cmd=[t/'clang++.exe','-O3','-std=c++20','-mavx2','-ffp-contract=off','-I'+str(fork/'runtime/include'),src/'cpu80_test.cpp',b/'probe.obj',b/'libps2runtime.a','-lsynchronization','-lws2_32','-o',d/'cpu.exe']
sp.run(cmd,env=env,check=True)
log=sp.check_output([d/'cpu.exe'],cwd=d,env=env)
print(log.decode('ascii'))
if log.count(b'PASS ')!=3:raise RuntimeError('Incomplete CPU checks')
(d/'checks.txt').write_bytes(log)
