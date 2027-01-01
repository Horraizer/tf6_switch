"""Build only the cached PSMT8 upload kernel with the pinned SDK."""
from build import ART, FORK, IMAGE, linux, require
import os
import subprocess, sys, hashlib, re, struct
from pathlib import Path
sys.path.insert(0,str(FORK/'scripts'))
from wgsl_dksh import decode_dksh_meta
from check_dksh_spills import parse_dksh_table, decode_program

def build(tag):
    name=entry='tf6_pages'
    work=ART/tag
    require(tag.startswith('r79-') and tag.isascii() and work.parent==ART,'New output required')
    work.mkdir()
    src=FORK/'runtime/src/gs/gpu/deko'
    shader=src/(name+'.wgsl')
    code=f"""import sys
from pathlib import Path
sys.path.insert(0,'/src/scripts')
import wgsl_dksh as d
f=Path('/src/runtime/src/gs/gpu/deko/{name}.wgsl')
d.compile_program('/naga/naga','/opt/devkitpro/tools/bin/uam',f,f.read_text(),'{entry}','comp','/out')
"""
    cmd=['wsl','-d',os.environ.get('TF6_DISTRO','Ubuntu'),'--exec','docker','run','--pull','never','--rm','--network','none',
         '-v',linux(FORK)+':/src:ro','-v',linux(ART/'naga/bin')+':/naga:ro','-v',linux(work)+':/out',
         IMAGE,'python3','-B','-c',code]
    subprocess.run(cmd,check=True)
    glsl=(work/(entry+'.comp')).read_text()
    require('atomic' not in glsl and glsl.count('_group_0_binding_0_cs[')==5 and glsl.count('_group_0_binding_6_cs[')==5 and '%' not in glsl,'Unexpected shader')
    data=(work/(entry+'.dksh')).read_bytes()
    words=list(struct.unpack('<%dI'%(len(data)//4),data))
    gprs,scratch,early=decode_dksh_meta(words)
    info=decode_program(words)
    require(info['stage']=='Comp' and not info['local_pos'] and not info['local_neg'] and scratch==2048 and not early and gprs>0,'Unexpected upload shader metadata')
    sha=hashlib.sha256(data).hexdigest()
    print(entry,gprs,'GPR, bytes',len(data),sha)
    return src,shader,words,gprs,sha

def install(tag):
    src,shader,words,gprs,sha=build(tag)
    entry=shader.stem
    index=51
    array='kProgram'+str(index)
    table=src/'dksh_table.cpp'
    manifest=src/'dksh_manifest.hpp'
    entries,arrays=parse_dksh_table(table)
    if entry in dict(entries):
        require(arrays[dict(entries)[entry]]==words,'Embedded shader differs')
        print('Already installed, all words match')
        return
    require(len(entries)==index and entry not in table.read_text(),'Unexpected baseline')
    def before(s,key,extra):
        require(s.count(key)==1,key)
        return s.replace(key,extra+key)
    header='// '+shader.name+' sha256 '+hashlib.sha256(shader.read_bytes()).hexdigest()+'\n'
    text=before(table.read_text(),'#include "dksh.hpp"',header)
    lines=['alignas(256) const std::uint32_t '+array+'[] = {']
    for i in range(0,len(words),12):
        lines.append('    '+', '.join('0x%08x'%w for w in words[i:i+12])+',')
    text=before(text,'}  // namespace\n\nconst DkshProgram','\n'.join(lines)+'\n};\n')
    text=before(text,'};\nconst std::size_t kDkshProgramCount','    {"'+entry+'", DkshStage_Comp, '+array+', sizeof '+array+' / 4},\n')
    meta=before(manifest.read_text(),'};\ninline constexpr std::size_t kDkshManifestCount',
        '    {"'+entry+'", "comp", %du, %du, 2048u, false, "%s"},\n'%(len(words),gprs,sha))
    table.write_bytes(text.encode('ascii'))
    manifest.write_bytes(meta.encode('ascii'))
    updated,newarray=parse_dksh_table(table)
    require(updated[:index]==entries and all(newarray[k]==v for k,v in arrays.items()),'Original modules changed')
if __name__=='__main__':install(sys.argv[1])
