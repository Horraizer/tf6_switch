"""Build locally. All outputs are private, per-run and outside version control."""
from translate import ROOT, FORK, GAME, BOOT, ISO, ELF, translate, digest, checked, require, entries
from pathlib import Path
import save78, cpu80, iop82
import argparse, json, hashlib, os, shutil, subprocess, sys, zipfile, struct, time

SDK = '21ce635c10411bf243629df089cd76c1056e171ea0120c93c8c70b9acafa0353'
IMAGE = 'devkitpro/devkita64@sha256:1fc388c3a0d34bd2045a6dadcb1020e069d5f876a187fd705de14b4440c00282'
TITLE = 'thunder-force-vi'
ART = ROOT/'artifacts'

def linux(p):
    s = p.resolve().as_posix()
    require(s.isascii() and s[1:3]==':/', 'Use an ASCII local drive path')
    return '/mnt/'+s[0].lower()+s[2:]

def git(*args):
    return subprocess.check_output(['git',*args],cwd=FORK).decode('ascii').strip()

def sources(dest):
    require(not git('status','--porcelain','-uno'), 'Commit the fork changes first')
    gen = FORK/'generated/tf6'
    checked(GAME/'disc'/BOOT,ELF)
    require(entries(GAME/'disc'/BOOT) <= {int(x,16) for x in (GAME/'entries.txt').read_text().split()},'Missing constructor entries')
    log = (GAME/'explore.log').read_text(errors='replace')
    require('stopped after 15000 frames' in log and 'frame limit reached' in log and 'STAGE01.BIN' in log,'Incomplete route')
    require(not (GAME/'misses.txt').exists() or not (GAME/'misses.txt').read_text().strip(),'Unresolved misses')
    require(len(list(gen.glob('vu1_*.cpp'))) > 1,'No VU bodies')
    require(b'goto L_001D7D00;' in (gen/'unit_0035.cpp').read_bytes(),'Regenerate EE units with the stage 5 entry point')
    sha = git('rev-parse','HEAD')
    subprocess.run(['git','archive','--format=zip','-o',dest,sha],cwd=FORK,check=True)
    hs = hashlib.sha256()
    with zipfile.ZipFile(dest,'a',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as archive:
        for f in sorted(gen.iterdir()):
            if f.suffix in ('.hpp','.cpp','.h','.inc'):
                data=iop82.inject(f.name,cpu80.inject(f.name,save78.inject(f.name,f.read_bytes())))
                hs.update(f.name.encode('ascii')+b'\0'+data)
                archive.writestr('generated/tf6/'+f.name,data)
        require(not (gen/save78.header.name).exists(),'Stale save header')
        data=save78.header.read_bytes()
        hs.update(b'tf6_save.hpp\0'+data)
        archive.writestr('generated/tf6/tf6_save.hpp',data)
        require(not (gen/cpu80.header.name).exists(),'Stale CPU header')
        data=cpu80.header.read_bytes()
        hs.update(b'tf6_cpu.hpp\0'+data)
        archive.writestr('generated/tf6/tf6_cpu.hpp',data)
        require(not (gen/iop82.header.name).exists(),'Stale IOP header')
        data=iop82.header.read_bytes()
        hs.update(b'tf6_iop.hpp\0'+data)
        archive.writestr('generated/tf6/tf6_iop.hpp',data)
    return sha,hs.hexdigest()

def launch(profile):
    lines = (ROOT/'profiles'/(profile+'.ini')).read_text('ascii').splitlines()
    config = dict(line.split('=',1) for line in lines)
    require(len(config)==len(lines) and 'PS2_CLOCK_FORCE' not in config,'Invalid clock overrides')
    if profile!='oc-diagnostic':
        require(all(config['PS2_'+k+'_MHZ']=='0' for k in ('CPU','GPU','MEM')),'Expected system clocks')
    card=[] if config.get('TF6_SAVE')=='1' else ['--memcard',TITLE+'.ps2']
    if config.get('TF6_ASSETS')=='1':
        return '\n'.join(['assets/'+BOOT,'--disc','assets/disc_manifest.tsv',*card,'--widescreen',*lines,''])
    return '\n'.join(['disc/'+BOOT,'--disc','disc.iso',*card,'--widescreen',*lines,''])

def package(out,iso,profile):
    pkg=out/'package/switch/ps22switch'/TITLE
    pkg.mkdir(parents=True)
    nro=out/'ps2run.nro'
    elf=out/'ps2run.elf'
    with nro.open('rb') as f:
        head=f.read(128)
        require(head[16:20]==b'NRO0','No NRO0')
        f.seek(struct.unpack_from('<I',head,24)[0])
        require(f.read(4)==b'ASET','No NRO assets')
    with elf.open('rb') as f:
        head=f.read(32)
        require(head[:5]==b'\x7fELF\x02' and struct.unpack_from('<H',head,18)[0]==183,'Not AArch64')
    shutil.copyfile(nro,pkg/(TITLE+'.nro'))
    checked(pkg/(TITLE+'.nro'),digest(nro))
    settings=launch(profile)
    if 'TF6_ASSETS=1' in settings.splitlines():
        from assets91 import extract
        extract(iso,pkg/'assets')
    else:
        (pkg/'disc').mkdir()
        shutil.copyfile(GAME/'disc'/BOOT,pkg/'disc'/BOOT)
        checked(pkg/'disc'/BOOT,ELF)
        shutil.copyfile(iso,pkg/'disc.iso')
        checked(pkg/'disc.iso',ISO)
    if 'TF6_SHIPS=1' in settings.splitlines():
        ships=ART/'r101-dev/tf6-ships.bin'
        require(ships.is_file(),'Run hull_source.py and hull_bake.py before packaging')
        shutil.copyfile(ships,pkg/ships.name)
        checked(pkg/ships.name,digest(ships))
    (pkg/'launch.txt').write_bytes(settings.encode('ascii'))
    files=[elf,nro,out/'CMakeCache.txt',*(p for p in pkg.rglob('*') if p.is_file())]
    require(all(f.stat().st_size<2**32 for f in files),'FAT32 size exceeded')
    return {f.relative_to(out).as_posix(): ISO if f.name=='disc.iso' else digest(f) for f in files}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--iso',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--backend',choices=['nvk','dk3d'],default='dk3d')
    p.add_argument('--profile',choices=sorted(f.stem for f in (ROOT/'profiles').glob('*.ini')),default='play97')
    p.add_argument('--distro',default=os.environ.get('TF6_DISTRO','Ubuntu'))
    p.add_argument('--jobs',type=int,default=8)
    p.add_argument('--reuse',action='store_true',help='Use validated generated/tf6 from the current fork')
    args=p.parse_args()
    iso=args.iso.resolve()
    out=args.output.resolve()
    require(str(out).isascii() and str(iso).isascii() and 1<=args.jobs<=20,'Check paths and jobs')
    require(out.is_relative_to(ART) and not out.exists(),'Choose a fresh folder below nx/artifacts')
    out.mkdir(parents=True)
    os.environ['PATH']=os.pathsep.join([str(ART/'llvm-mingw-20260908-ucrt-x86_64/bin'),str(Path(sys.executable).parent),os.environ['PATH']])
    os.environ['PS2_JOBS']=str(args.jobs)
    checked(iso,ISO)
    checked(ART/'nvk.zip',SDK)
    if not args.reuse:
        with (out/'translate.log').open('wb') as log:
            subprocess.run([sys.executable,'-B',ROOT/'scripts/translate.py',iso],check=True,stdout=log,stderr=subprocess.STDOUT)
    subprocess.run([sys.executable,'-B',ROOT/'scripts/r4.py'],check=True)
    subprocess.run([sys.executable,'-B',ROOT/'scripts/r5.py'],check=True)
    sha,gen=sources(out/'source.zip')
    cmd=['wsl','-d',args.distro,'--exec','docker','run','--rm','--network','none',
         '-v',linux(out)+':/out','-v',linux(out/'source.zip')+':/in/source.zip:ro',
         '-v',linux(ART/'nvk.zip')+':/in/nvk.zip:ro','-v',linux(ROOT/'scripts/cross.sh')+':/cross.sh:ro',
         IMAGE,'bash','/cross.sh',args.backend,str(args.jobs)]
    info=dict(fork=sha,generated_sha256=gen,sdk=SDK,profile=args.profile,backend=args.backend,command=cmd)
    meta=out/'manifest.json'
    meta.write_text(json.dumps(info,indent=2),encoding='ascii')
    print(subprocess.list2cmdline(cmd),flush=True)
    t=time.monotonic()
    with (out/'cross.log').open('wb') as log:
        r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
    info.update(cross_seconds=round(time.monotonic()-t,2),cross_exit=r.returncode)
    meta.write_text(json.dumps(info,indent=2),encoding='ascii')
    r.check_returncode()
    info['files']=package(out,iso,args.profile)
    meta.write_text(json.dumps(info,indent=2),encoding='ascii')
    print(meta)

if __name__=='__main__':
    main()
