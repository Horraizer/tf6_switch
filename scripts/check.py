"""Offline checks for the local adapter. No write to retail media."""
from build import *
from report import stats, windows
import re

for line in subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).split(b'\0'):
    if not line:
        continue
    path=ROOT/line.decode('ascii')
    require(not re.search(rb'[^\x09\x0a\x0d\x20-\x7e]',path.read_bytes()),str(path))
print('ASCII files OK')
for path in ROOT.rglob('*'):
    require(path.relative_to(ROOT).as_posix().isascii(),'Non-ASCII path')
print('ASCII paths OK')
for profile in (ROOT/'profiles').glob('*.ini'):
    x=launch(profile.stem)
    card=[] if 'TF6_SAVE=1' in x.splitlines() else ['--memcard',TITLE+'.ps2']
    inputs=['assets/'+BOOT,'--disc','assets/disc_manifest.tsv'] if profile.stem in ('play91','measure92','play93','measure93','play94','measure94','play95','measure95','play96','measure96','play97','measure97','play101','measure101') else ['disc/'+BOOT,'--disc','disc.iso']
    require(x.splitlines()[:4+len(card)]==[*inputs,*card,'--widescreen'],'Bad arguments')
    require(x.splitlines().count('--memcard')==int(bool(card)),'Card driver')
    require('PS2_CLOCK_FORCE' not in x and x.splitlines().count('--widescreen')==1,'Bad profile')
require(launch('intro')==launch('resident').replace('--memcard\n'+TITLE+'.ps2\n','')+'TF6_SAVE=1\n','Native save profile')
require(launch('quick')==launch('intro')+'TF6_QUICK=1\n','Quick boot')
require(launch('quick79')==launch('quick')+'TF6_PAGES=1\nTF6_IDS=1\n','Page reuse')
require(launch('fx85')==launch('quick79')+'TF6_FX=1\n','Direct FX')
require(launch('particles86')==launch('fx85')+'TF6_PARTICLES=1\n','Particle FX')
require(launch('fx86')==launch('particles86')+'TF6_EFFECT_SHADER=1\n','Stable FX')
require(launch('play87')==launch('fx86').replace('TF6_FPS=1','TF6_FPS=0'),'Hidden FPS at startup')
require(launch('play91').splitlines()[3:]==launch('play88').splitlines()[3:]+['TF6_ASSETS=1','PS2_DEKO3D_TRACE=0'],'Asset settings')
require(launch('play88')==launch('play87')+'TF6_PALETTES=1\n','Palette retention')
require(launch('measure92')==launch('play91')+'PS2_WAIT_STATS=1\nPS2_VU_COUNT=1\nPS2_DEKO_TIME=1\nPS2_GS_HW_STATS=1\nPS2_IOP_LOAD=1\n','Diagnostic settings')
for current,old in [('play93','play91'),('measure93','measure92')]:
    require(launch(current)==launch(old)+'TF6_VIF_PAIR=1\n','VIF batching')
for current,old in [('play94','play93'),('measure94','measure93')]:
    require(launch(current)==launch(old)+'TF6_VIF_LIST=1\nTF6_STRIPS=1\n','VIF and GIF shortcuts')
for current,old in [('play95','play94'),('measure95','measure94')]:
    require(launch(current)==launch(old)+'TF6_ADD=1\nTF6_FOG=1\n','FX shortcuts')
for current,old in [('play96','play95'),('measure96','measure95')]:
    require(launch(current)==launch(old)+'TF6_HULL=1\n','Player hull settings')
for current,old in [('play97','play96'),('measure97','measure96')]:
    require(launch(current)==launch(old)+'TF6_HIRES=1\n','2x player window')
for current,old in [('play101','play97'),('measure101','measure97')]:
    require(launch(current)==launch(old)+'TF6_SHIPS=1\n','Ship settings')
print('Launch profiles OK')
rows=[dict(us=i*16666,frame=i,manual='0') for i in range(1800)]
rows[701]['manual']='1'
rows[799]['manual']='1'
rows[1600]['manual']='1'
groups=windows(rows,60)
require(len(groups)==2 and groups[0]==[701*16666-10000000,799*16666+2000000],'Window merging')
test=[dict(us=u,frame=i,manual='0') for i,u in enumerate((0,16667,66667,83334))]
s=stats(test,60)
require(s['estimated_extra_periods']==2 and s['worst_after_frame']==1,'Three periods')
require(len(windows(test,60))==1,'Automatic capture')
print('Trace tests OK')
require(git('rev-parse','HEAD^{tree}')=='a1dba9b22f6b9c330930cce12e50816acb27c6e0','Wrong fork tree')
targets=entries(GAME/'disc'/BOOT)
require(len(targets)==70 and 0x1d7d00 in targets,'Bad constructor or callback entries')
require((ROOT/'scripts/reports.txt').read_text().count('\n#\n')==14, 'Report count')
require('TF6_FPS=1' in launch('stock') and 'PS2_RECORD=0' in launch('stock'),'Gameplay flags')
require(b'goto L_001D7D00;' in (FORK/'generated/tf6/unit_0035.cpp').read_bytes(),'Missing boss callback')
print('Local input and source checks OK')
from log5 import analyze
event='[tf6] presents=300 fps=60.00 max_ms=19.21 over20=0 over50=0 fence_ms=2.00 submits=310'
slow='[tf6] presents=300 fps=30.00 max_ms=72.50 over20=9 over50=1 fence_ms=3.00 submits=620'
summary=analyze(event+chr(10)+slow)['present']
require(summary['approx_fps']==40 and summary['over50']==1 and summary['intervals']==600,'Pacing report')
require('present' not in analyze('[deko] 60 submissions in 1.0 s'),'Submissions reported as FPS')
from r5 import EXPECTED
checked(FORK/'generated/tf6/tf6_iop.cpp',EXPECTED)
sample='[gputime] per submission over 120: whole list 8.00 ms, of it queue-write copies 0.45 ms, lists start 9.00 ms apart, passes not timed 1'
passes='[gputime]   dispatch sample                 4.00 ms,    3.0 passes'
r=analyze('\n'.join([sample,sample.replace('8.00','12.00'),passes,'[tf6] direct views=120 copies=118']))
gpu=r['gpu_per_submission']
require('present' not in r and gpu['mean_list_ms']==10 and gpu['untimed']==2,'GPU report')
require(gpu['slowest'][0]['passes']==[dict(name='dispatch sample',ms=4,count=3)] and r['last_scanout_sample']['copies']==118,'GPU passes')
store=analyze('[gshw] batches 4000: loads for other buffers 2; write-backs 100 (with depth 20)')
require(store['last_store_sample']==dict(batches=4000,colour=100,depth=20),'Store counts')
stock=launch('stock')
require(launch('auto-no-aa')==stock+'TF6_ASPECT=1\n','Auto without AA')
for name,mode in [('auto',1),('original',2)]:
    require(launch(name)==launch('aa')+f'TF6_ASPECT={mode}\n','Aspect profile '+name)
require(launch('aa')==stock+'TF6_AA=1\n','AA profile')
require(launch('standard')==stock.replace('TF6_INDEX=1','TF6_INDEX=0'),'Standard geometry profile')
require(launch('texel')==stock+'PS2_DEKO_TEXEL=1\n','Texel profile')
require(launch('compat')==stock.replace('TF6_INDEX=1\n','').replace('TF6_SCAN=1\n','').replace('TF6_DIRECT=1','TF6_DIRECT=0'),'Compatibility profile')
require(launch('sharp')==stock.replace('PS2_LOOK=crisp','PS2_LOOK=sharp_edges'),'Sharp profile')
require(launch('native')==launch('auto')+'PS2_VIF_DIRECT=1\n','Direct VIF')
require(launch('resident')==launch('native')+'PS2_HW_RESIDENT=1\n','Resident textures')
require(launch('light')==launch('resident')+'PS2_WAIT_STATS=1\n','Light counter profile')
require(launch('measure')==launch('light')+'PS2_VU_COUNT=1\nPS2_DEKO_TIME=1\nPS2_GS_HW_STATS=1\n','Performance profile')
require(launch('gpu')==launch('light')+'PS2_DEKO_TIME=2\nPS2_GS_HW_STATS=1\nTF6_COUNTS=1\n','GPU diagnostic')
pacing='[tf6] pacing end=300 us=5100000 median_us=16667 p99_us=22400 peak_us=88180 at=44 ontime=293 over20=7 over50=1 streak=2 until=45'
p=analyze(pacing+'\n'+pacing.replace('end=300','end=900')+'\n[tf6] shapes=11 compact=9')
require('present' not in p and p['pacing']['intervals']==600 and p['pacing']['dropped_windows']==1,'Pacing gaps')
require(p['pacing']['worst_interval']==44 and p['pacing']['over50']==2 and p['geometry']['submitted_vertices']==39,'Pacing counts')
m=analyze('[tf6] buffer binds=100001 skipped=40000\n[tf6] English film BEND.SFD')
require(m['buffer_bind_calls']['emitted']==60001 and m['english_films']==['BEND.SFD'],'R7.2 log')
require(launch('rebind')==stock+'TF6_REBIND=1\n','Rebind control')
require(launch('original-fmv')==stock+'TF6_ORIGINAL_FMV=1\n','Movie control')
require(launch('copy')==stock.replace('TF6_SCAN=1\n',''),'Copy comparison')
x=analyze('[tf6] scan sampled=287 copied=13 restored=11')
require(x['scanout']['avoided_copy_payload_bytes']==276*640*448*4,'Scanout statistics')
perf=analyze("""[tf6] backend=dk3d trace=off reference=0
[cores] this process may use cores 0xf
[spu2] process core mask 0xf: audio worker started (requested core 3)
[wait-stats]   emulation thread: 12.37 ms/frame of its own CPU time, 3.34 ms/frame waiting (counted above)
[tf6] ee frame=180 loop_entries=450 loop_cycles=821 vu0_interp=301
[tf6] vu frame=120 cpu60_ms=270.000 vu1_interp=21 native_v4=432 qwords=600
[tf6] vu frame=180 cpu60_ms=330.000 vu1_interp=32 native_v4=582 qwords=780
[gshw] batches 155: write-backs 52 (with depth 3); rt hits 345 copies 93
[gshw] decodes 786 (12645 texels), reused 200, kept found 25, read in place 7""")
require(perf['backend']=='dk3d' and perf['core_mask']=='0xf' and len(perf['audio_events'])==1,'Core parsing')
require(perf['ee_thread']['mean_window_cpu_ms']==12.37 and perf['last_ee_totals']['loop_entries']==450,'EE timing')
require(perf['vu_thread']['mean_cpu_ms_per_present_marker']==5 and perf['vu_thread']['last_totals']['vu1_interp']==32,'VU timing')
require(perf['last_decode_sample']['texels']==12645 and perf['last_rt_sample']['copies']==93,'GS timing')
require(not {'ee_thread','vu_thread','last_decode_sample'} & set(analyze('')),'Missing counters')
detail=analyze(sample+'\n'+passes.replace('sample','upload_packed')+'\n[vu1] compiled 23 interpreted 5000 (wait 31): 01AA:5000')
require(detail['last_vu1_detail']['misses']=={'01AA':5000},'Missing VU addresses')
require(detail['gpu_per_submission']['upload_packed_slowest_index_ms_passes']==[(0,4,3)],'Upload timings')
res=analyze('[gshw] resident same 5 hits 7 small 9 box_pixels 517')
require(res['last_resident_sample']==dict(same_batch=5,direct_index=7,small=9,box_pixels=517),'Resident stats')
print('Static IOP, GPU and present report OK')
require(analyze('[tf6] cached pages jobs=4 bytes=65536 converted=32768')['last_page_sample']==dict(jobs=4,bytes=65536,converted=32768),'Page counters')
