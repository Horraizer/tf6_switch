from translate import GAME,ROOT,BOOT,FORK,require,digest
from pathlib import Path
import sys,subprocess,os,time,re,json
def run(name,frames=16500,profile=False,extra=None,captures=None,inputs=None):
    d=ROOT/'artifacts'/name
    require(name.isascii() and d.parent==ROOT/'artifacts' and not d.exists(),'New directory required')
    d.mkdir()
    env={k:v for k,v in os.environ.items() if not k.startswith(('PS2_','TF6_'))}
    env.update(PS2_GS_HW='1',PS2_HW_DECODE='1',PS2_GS_HW_SLOTS='16',PS2_GS_HW_KEEP24='1',
               PS2_GS_HW_LAZY_Z='1',PS2_GS_HW_SCISSOR_LOAD='1',PS2_LAZY_CLUT='1',PS2_GS_HW_ZFMT='auto',
               TF6_COUNTS='1',PS2_TIME='7200,3600',PS2_AUDIO_DUMP=str(d/'mix.wav'),
               PS2_EE_LIVE='0',PS2_IOP_LIVE='0',PS2_VU_LIVE='0')
    if profile:env.update(PS2_IOP_LOAD='1',PS2_GS_HW_STATS='1',PS2_GPU_WGPU_TIME='600',
                PS2_PARTS='1',PS2_VU_SPLIT='1',PS2_IOP_MANIFEST=str(d/'blocks.txt'))
    if extra:env.update(extra)
    cmd=[FORK/'build/tf6-vk/ps2run.exe',GAME/'disc'/BOOT,'--disc',GAME/'disc.iso',
        '--memcard',d/'new.ps2','--misses',d/'misses.txt','--rtc','1700000000','--no-record','--widescreen',
        '--frames',str(frames),'--frames-dir',d]
    if captures is None:cmd+=['--frame-every','120']
    else:
        cmd+=['--frame-every','0']
        for n in captures:cmd+=['--frame-at',str(n)]
    for p in ((ROOT/'scripts/easy.txt').read_text().split() if inputs is None else inputs):
        if int(p.split(':')[0])<frames:cmd+=['--press',p]
    start=time.monotonic()
    with (d/'run.log').open('wb') as log:
        subprocess.run(cmd,cwd=d,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    log=(d/'run.log').read_text(errors='replace')
    require('frame limit reached' in log and 'STAGE01.BIN' in log and 'hardware rasterizer path on' in log,'incomplete')
    require(not (d/'misses.txt').exists() or not (d/'misses.txt').read_text().strip(),'missing code')
    require(not any(x in log for x in ('[gpu] error','Validation Error','not supported here','unsupported Vulkan','bad Vulkan','using the software renderer')),'gpu errors')
    hashes={p.name:digest(p) for p in d.glob('*.ppm')}
    require(len(hashes)==(frames//120 if captures is None else len(captures)) and (d/'mix.wav').stat().st_size>44,'missing captures')
    stats=dict(seconds=time.monotonic()-start,window=re.findall(r'\[time\] frames .+',log),
        cycles=re.findall(r'stopped after \d+ frames, (\d+) cycles',log)[0],audio=digest(d/'mix.wav'))
    print(name,stats,flush=True)
    stats['frames']=hashes
    (d/'results.json').write_text(json.dumps(stats,indent=2))
    return stats
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),'profile' in sys.argv,dict(v.split('=',1) for v in sys.argv[3:] if '=' in v))
