"""Inspect packaged files, generated entry points and linked modules."""
from build import *
import re, cpu80

def shaders():
    d=FORK/'runtime/src/gs/gpu'
    sys.path.insert(0,str(FORK/'scripts'))
    from check_dksh_spills import parse_dksh_table,decode_program
    path=d/'deko/dksh_table.cpp'
    for table in (path,d/'vk/spirv_table.cpp'):
        bindings=re.findall(r'^// (\S+.wgsl) sha256 (\w+)',table.read_text(),flags=re.M)
        require(bindings,'No source bindings in '+str(table))
        for name,expected in bindings:
            source=d/name if (d/name).exists() else d/'deko'/name
            checked(source,expected)
    entries_,arrays=parse_dksh_table(path)
    manifest=dict(re.findall(r'\{"([^"]+)",.*?"([a-f0-9]{64})"',(d/'deko/dksh_manifest.hpp').read_text()))
    require(len(entries_)==len(manifest)==52,'DKSH count')
    for name,key in entries_:
        code=arrays[key]
        require(hashlib.sha256(struct.pack('<%dI'%len(code),*code)).hexdigest()==manifest[name],name)
        if name.startswith('hw_') or name=='tf6_pages':
            info=decode_program(code)
            spill=info['local_pos'] or info['local_neg'] if info['stage']=='Comp' else info['scratch_bytes']
            require(not spill,'Spill '+name)
    print('Checked shader source digests and all 52 embedded DKSH payloads')

def audit(out):
    shaders()
    data=json.loads((out/'manifest.json').read_text())
    backend=data['backend']
    with zipfile.ZipFile(out/'source.zip') as source:
        require(source.read('generated/tf6/tf6_cpu.hpp')==cpu80.header.read_bytes(),'CPU header')
        for name in sorted(cpu80.targets):
            path='generated/tf6/'+name
            require(source.read(path)==cpu80.inject(name,(FORK/path).read_bytes()),'CPU edits '+name)
            require(path[:-4]+'.o' in (out/'cross.log').read_text(errors='replace'),'Missing object '+name)
        camera=source.read('generated/tf6/unit_000C.cpp')
        require(camera.startswith(b'#include "ps2/tf6_aspect.hpp"\n#include "ps2/system.hpp"\n') and
                camera.count(b'tf6::aspect::project(ps2::g_options.widescreen)')==1 and
                camera==(FORK/'generated/tf6/unit_000C.cpp').read_bytes(),'Wrong camera')
        unit=source.read('generated/tf6/unit_0035.cpp')
        require(b'goto L_001D7D00;' in unit and b'L_001D7D00:' in unit and
                unit==(FORK/'generated/tf6/unit_0035.cpp').read_bytes(),'Missing stage 5 callback')
    require('generated/tf6/unit_0035.o' in (out/'cross.log').read_text(errors='replace'),'Missing stage 5 compile')
    pinned=git('rev-parse','HEAD')
    require(data['fork']==pinned,'Wrong revision')
    require(data['cross_exit']==0 and data['profile']==('quick79' if backend=='dk3d' else 'stock'),'Unexpected build profile')
    pkg=out/'package/switch/ps22switch'/TITLE
    require(data['files'][(pkg/'disc.iso').relative_to(out).as_posix()]==ISO,'Unexpected disc')
    for f,expected in data['files'].items():
        checked(out/f,expected)
    require((pkg/'launch.txt').read_bytes()==launch(data['profile']).encode('ascii'),'Launch mismatch')
    checked(pkg/'disc'/BOOT,ELF)
    head=(pkg/(TITLE+'.nro')).read_bytes()
    start=struct.unpack_from('<I',head,24)[0]
    require(head[16:20]==b'NRO0' and head[start:start+4]==b'ASET','Bad header')
    nacp=start+struct.unpack_from('<Q',head,start+24)[0]
    require(head[nacp:].startswith(b'Thunder Force VI NX\0'),'NACP')
    require(b'[tf6] backend=' in head and (b'dk3d\0' in head)==(backend=='dk3d'),'Bad backend label')
    require(all(k in head for k in [b'BOOT_MC',b'REPORT_REPORT15',b'MENU_SELECT_PARTS0',b'BOSS6_BOSS_E6']), 'Missing English textures')
    cache=(out/'CMakeCache.txt').read_text()
    require('PS2_SWITCH_GPU_BACKEND:STRING='+backend in cache,'Wrong backend')
    log=(out/'cross.log').read_text()
    require('_start at 0000000000000000' in log and 'Machine:                           AArch64' in log,'ELF')
    obj='wgpu_deko.o' if backend=='dk3d' else 'wgpu_vk.o'
    require(obj in log,'Missing renderer')
    cmd=['wsl','-d',os.environ.get('TF6_DISTRO','Ubuntu'),'--exec','docker','run','--rm','--network','none','-v',linux(out)+':/out:ro',IMAGE,
        '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-C','--defined-only','/out/ps2run.elf']
    syms=subprocess.check_output(cmd).decode(errors='replace')
    for marker in (b'TF6_SAVE',b'TF6_QUICK',b'thunder-force-vi.sav',b'[tf6-save] skipped',b'SAVE ERROR'):
        require(marker in head,'Missing save code '+str(marker))
    require(b'[tf6] R8.0 FPS=' in head and b'tf6-present.csv' in head and b'.tf6-prev' in head,'Missing R7 changes')
    require(head[nacp+0x3060:nacp+0x3070].rstrip(b'\0')==b'0.8.0','Wrong version')
    require(all(k in head for k in [b'BEND.SFD',b'NEND.SFD',b'STAFF.SFD',b'GEND03.SFD',
        b'TF6_ORIGINAL_FMV',b'I bear the name of Orn Faust.',b'[tf6] English film']),'No English film patch')
    if backend=='dk3d':
        require(all(flag in head for flag in (b'TF6_PAGES',b'TF6_IDS',b'tf6_pages',b'[tf6] cached pages jobs=',b'[tf6] page cache',b'PS2_HW_RESIDENT',b'resident same',b'PS2_VIF_DIRECT',b'PS2_WAIT_STATS',b'PS2_VU_COUNT',
            b'PS2_DEKO_TIME',b'cpu60_ms=',b'loop_entries=')),'Missing instrumentation')
        require('PS2_SWITCH_LTO:BOOL=OFF' in cache and 'PS2_SWITCH_PGO:STRING=OFF' in cache,'Unexpected optimizer flags')
        require(b'fs_tf6_scan' in head and b'[tf6] texture scan path' in head and
                b'[tf6] scan sampled=' in head and b'TF6_SCAN' in head,'Missing scanout support')
        from check_dksh_spills import parse_dksh_table,decode_program
        modules,words=parse_dksh_table(FORK/'runtime/src/gs/gpu/deko/dksh_table.cpp')
        require(b'TF6_AA' in head and b'[tf6] direct edge AA ready' in head,'Missing AA switch')
        require(b'TF6_ASPECT' in head and b'[tf6] aspect=' in head,'No aspect configuration')
        for name in ('fs_tf6_scan','fs_tf6_aa','fs_tf6_flat','tf6_pages'):
            code=words[dict(modules)[name]]
            binary=struct.pack('<%dI'%len(code),*code)
            require(name.encode() in head and binary in head and (name=='tf6_pages' or not decode_program(code)['scratch_bytes']),
                    'Missing scanout DKSH or spill '+name)
        require(launch('aa')==launch('stock')+'TF6_AA=1\n','Unexpected AA overrides')
        require(b'[tf6] buffer binds=' in head and b'TF6_REBIND' in head,'Missing range cache')
        require('host/tf6_noegl.o' in log and 'vk_icdGetInstanceProcAddr' not in syms and 'nir_opt_algebraic' not in syms,'Mesa linked into direct renderer')
        require(b'[tf6] GPU colour copy' in head and b'fs_fast' in head,'No direct copy or crisp blit')
    require(b'[tf6] triangle index buffer ready' in head and b'[tf6] pacing end=' in head,'Missing R7 code')
    config=launch('stock').splitlines()
    require(all(k in config for k in ['TF6_SCAN=1','TF6_INDEX=1','TF6_DIRECT=1','TF6_CRISP=1','PS2_LOOK=crisp','PS2_GS_HW_SLOTS=8','PS2_PRESENT_SKIP=0']) and 'TF6_PREFETCH=1' not in config,'Invalid R7 defaults')
    require(b'[tf6] static IOP active' in head and 'generated/tf6/tf6_iop.o' in log, 'Missing static IOP')
    required=['wgpuRenderPassEncoderSetIndexBuffer','wgpuRenderPassEncoderDrawIndexed','register_tf6_iop()', 'ps2::iop::live::bind_static(', 'register_generated_vu()', 'SDL_OpenAudioDevice','SDL_GameControllerOpen','ps2::flush_memory_card(bool)',
              'wgpuDeviceGetLimits','wgpuSurfaceConfigure','tf6::finish()','ps2::picture_frame()']
    if backend=='nvk':
        required+=['wgpuSurfaceUnconfigure','wgpuCommandEncoderCopyTextureToBuffer']
    else:
        required+=['ps2::gs::gpu::deko::Swapchain::present()','wgpuCommandEncoderCopyTextureToBuffer']
    for symbol in required:
        require(symbol in syms,symbol)
    ee=set(re.findall(r' T gen::unit_([A-F0-9]+)\(',syms))
    vu=set(re.findall(r' T gen::vu1_([A-F0-9]+)\(',syms))
    require(len(ee)==97 and len(vu)==17,f'Units {len(ee)} / {len(vu)}')
    for line in (ART/'r4-vu1.txt').read_text().splitlines():
        if line and not line.startswith('#'):
            key,entry,sha,size,source=line.split()
            require(key.upper() in vu,'Missing VU '+key)
            checked(GAME/'vu1'/(key.upper()+'_'+entry[-4:].upper()+'.bin'),sha)
    print(backend,len(ee),'EE units',len(vu),'VU1 programs',len(head),'NRO bytes',digest(out/'ps2run.nro'))
    return data['generated_sha256']

if __name__=='__main__':
    if len(sys.argv)>1:
        for name in sys.argv[1:]:
            require(name in ('r80-final-nvk','r80-final-deko'),'Unexpected build name')
            audit(ART/name)
    else:
        generated=audit(ART/'r80-final-deko')
        if (ART/'r80-final-nvk/manifest.json').exists():
            require(audit(ART/'r80-final-nvk')==generated,'Different AOT inputs')
