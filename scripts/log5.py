"""Summarize queue counters and completed presents separately."""
from pathlib import Path
import sys,re,json

def analyze(text):
    clock={k:int(v) for k,v in re.findall(r'\[tf6\] boot (\w+) Hz=(\d+)',text)}
    title=re.findall(r'\[tf6\] (R\d+(?:\.\d+)?) FPS=',text)
    data={'build':title,'clock':clock,'wide':'--widescreen' in text}
    def last(pattern,field):
        matches=re.findall(pattern,text)
        if matches:data[field]=matches[-1]
    last(r'\[tf6\] backend=(\w+)','backend')
    last(r'\[(?:cores|spu2)\] (?:this process may use cores|process core mask) (0x[\da-fA-F]+)','core_mask')
    audio=re.findall(r'\[spu2\] (process core mask [^\r\n]+|core 3 watchdog[^\r\n]+|audio worker migrated[^\r\n]+)',text)
    if audio:data['audio_events']=audio
    def sample(pattern,field,names):
        rows=re.findall(pattern,text)
        if rows:data[field]=dict(zip(names.split(),map(int,rows[-1])))
    sample(r'\[tf6\] ee frame=(\d+) loop_entries=(\d+) loop_cycles=(\d+) vu0_interp=(\d+)',
           'last_ee_totals','frame loop_entries loop_cycles vu0_interp')
    sample(r'\[gshw\] batches [^\n]*rt hits (\d+) copies (\d+)','last_rt_sample','hits copies')
    sample(r'\[gshw\] decodes (\d+) \((\d+) texels\), reused (\d+), kept found (\d+), read in place (\d+)',
           'last_decode_sample','decodes texels reused kept_found in_place')
    sample(r'\[gshw\] resident same (\d+) hits (\d+) small (\d+) box_pixels (\d+)',
           'last_resident_sample','same_batch direct_index small box_pixels')
    details=re.findall(r'\[vu1\] compiled (\d+) interpreted (\d+) \(wait (\d+)\):([^\r\n]*)',text)
    if details:
        comp,interp,wait,pcs=details[-1]
        data['last_vu1_detail']=dict(compiled=int(comp),interpreted=int(interp),wait=int(wait),
            misses={pc:int(n) for pc,n in re.findall(r'([0-9a-fA-F]{4}):(\d+)',pcs)})
    ee=[(float(a),float(b)) for a,b in re.findall(
        r'\[wait-stats\]\s+emulation thread: ([\d.]+) ms/frame of its own CPU time, ([\d.]+) ms/frame waiting',text)]
    if ee:
        data['ee_thread']=dict(windows=len(ee),mean_window_cpu_ms=round(sum(a for a,b in ee)/len(ee),3),
            mean_window_wait_ms=round(sum(b for a,b in ee)/len(ee),3),max_cpu_ms=max(a for a,b in ee))
    vu=[(int(f),float(ms),int(c),int(p),int(q)) for f,ms,c,p,q in re.findall(
        r'\[tf6\] vu frame=(\d+) cpu60_ms=([\d.]+) vu1_interp=(\d+) native_v4=(\d+) qwords=(\d+)',text)]
    if vu:
        f,ms,c,p,q=vu[-1]
        data['vu_thread']=dict(windows=len(vu),mean_cpu_ms_per_present_marker=round(sum(r[1] for r in vu)/(60*len(vu)),4),
            peak_window_ms_per_marker=round(max(r[1] for r in vu)/60,4),last_totals=dict(frame=f,vu1_interp=c,native_v4=p,qwords=q))
    q=[(int(n),float(s),float(w)) for n,s,w in re.findall(
        r'\[deko\] (\d+) submissions in ([\d.]+) s .*\n\[deko\] last 60: ([\d.]+) ms waiting',text)]
    if q:
        intervals=[(n,round(t-s,2),w) for (prev,s,_),(n,t,w) in zip(q,q[1:]) if n==prev+60]
        data['queue']={'samples':len(q),'peak_wait_ms_per_60':max(w for n,s,w in q),
                       'longest_windows_end_submit_seconds_wait_ms':sorted(intervals,key=lambda r:-r[1])[:6]}
    groups=[(int(n),float(f),float(m),int(a),int(b),float(w),int(u)) for n,f,m,a,b,w,u in re.findall(
        r'\[tf6\] presents=(\d+) fps=([\d.]+) max_ms=([\d.]+) over20=(\d+) over50=(\d+) fence_ms=([\d.]+) submits=(\d+)',text)]
    if groups:
        count=sum(r[0] for r in groups)
        seconds=sum(r[0]/r[1] for r in groups if r[1]>0)
        data['present']={'intervals':count,'approx_fps':round(count/seconds,3) if seconds and all(r[1]>0 for r in groups) else None,
                         'max_ms':max(r[2] for r in groups),'over20':sum(r[3] for r in groups),
                         'over50':sum(r[4] for r in groups),'fence_ms':sum(r[5] for r in groups),
                         'lowest_fps_windows':sorted(groups,key=lambda r:r[1])[:6]}
    # Each GPU report covers 120 command submissions. The pass breakdown
    # lists the costliest 20 and may be nested, so never sum it into FPS.
    gpu=[]
    for line in text.splitlines():
        m=re.search(r'\[gputime\] per submission over 120: whole list ([\d.]+) ms, of it queue-write copies ([\d.]+) ms, lists start ([\d.]+) ms apart, passes not timed (\d+)',line)
        if m:
            gpu.append(dict(index=len(gpu),list_ms=float(m[1]),queue_copy_ms=float(m[2]),
                            apart_ms=float(m[3]),untimed=int(m[4]),passes=[]))
        elif gpu:
            m=re.search(r'\[gputime\]\s+(.+?)\s+([\d.]+) ms,\s+([\d.]+) passes',line)
            if m:gpu[-1]['passes'].append(dict(name=m[1],ms=float(m[2]),count=float(m[3])))
    if gpu:
        data['gpu_per_submission']=dict(windows=len(gpu),untimed=sum(w['untimed'] for w in gpu),
            mean_list_ms=round(sum(w['list_ms'] for w in gpu)/len(gpu),3),
            slowest=sorted(gpu,key=lambda w:-w['list_ms'])[:4])
        uploads=[(w['index'],p['ms'],p['count']) for w in gpu for p in w['passes'] if 'upload_packed' in p['name']]
        if uploads:data['gpu_per_submission']['upload_packed_slowest_index_ms_passes']=sorted(uploads,key=lambda v:-v[1])[:8]
    stores=re.findall(r'\[gshw\] batches (\d+): [^\n]*?write-backs (\d+) \(with depth (\d+)\)',text)
    if stores:
        data['last_store_sample']=dict(zip(('batches','colour','depth'),map(int,stores[-1])))
    copies=re.findall(r'\[tf6\] direct views=(\d+) copies=(\d+)',text)
    if copies:data['last_scanout_sample']=dict(views=int(copies[-1][0]),copies=int(copies[-1][1]))
    data['copy_recorded']='[tf6] GPU colour copy 640x448' in text
    data['invalid_copy']='invalid RGBA copy geometry' in text
    q=[tuple(map(int,t)) for t in re.findall(
        r'\[tf6\] pacing end=(\d+) us=(\d+) median_us=(\d+) p99_us=(\d+) peak_us=(\d+) at=(\d+) ontime=(\d+) over20=(\d+) over50=(\d+) streak=(\d+) until=(\d+)',text)]
    if q:
        count=300*len(q)
        elapsed=sum(a[1] for a in q)
        worst=max(q,key=lambda a:a[4])
        run=max(q,key=lambda a:a[9])
        data['pacing']=dict(intervals=count,mean_fps=round(1e6*count/elapsed,3) if elapsed else None,
            dropped_windows=sum(max(0,(a[0]-b[0])//300-1) for a,b in zip(q[1:],q)),
            ontime_fraction=sum(a[6] for a in q)/count,over20=sum(a[7] for a in q),over50=sum(a[8] for a in q),
            worst_ms=worst[4]/1000,worst_interval=worst[5],worst_window_p99_ms=max(a[3] for a in q)/1000,
            longest_over25=run[9],streak_end=run[10],
            window_columns='end us median_us p99_us peak_us peak_at ontime over20 over50 streak until',windows=q)
    shapes=re.findall(r'\[tf6\] shapes=(\d+) compact=(\d+)',text)
    if shapes:
        total,compact=map(int,shapes[-1])
        data['geometry']=dict(shapes=total,triangles_compact=compact,baseline_vertices=6*total,
            submitted_vertices=6*total-3*compact)
    binds=[(int(n),int(skipped)) for n,skipped in re.findall(r'\[tf6\] buffer binds=(\d+) skipped=(\d+)',text)]
    if binds:
        requested,skipped=binds[-1]
        if 0<=skipped<=requested and requested>0:
            data['buffer_bind_calls']=dict(requested=requested,skipped=skipped,emitted=requested-skipped,
                                         percent_avoided=round(100*skipped/requested,2))
    data['english_films']=re.findall(r'\[tf6\] English film ([A-Z0-9]+\.SFD)',text)
    scan=re.findall(r'\[tf6\] scan sampled=(\d+) copied=(\d+) restored=(\d+)',text)
    if scan:
        sampled,copied,restored=map(int,scan[-1])
        if restored<=sampled:
            data['scanout']=dict(sampled=sampled,copied=copied,restored=restored,
                                  avoided_copy_payload_bytes=(sampled-restored)*640*448*4)
    pages=re.findall(r'\[tf6\] cached pages jobs=(\d+) bytes=(\d+) converted=(\d+)',text)
    if pages:
        jobs,sent,converted=map(int,pages[-1])
        data['last_page_sample']=dict(jobs=jobs,bytes=sent,converted=converted)
    return data

if __name__=='__main__':
    print(json.dumps(analyze(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
