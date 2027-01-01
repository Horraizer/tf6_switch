"""Summarize guest vblanks and render_pending completions. Never infer scanout."""
import argparse, csv, json, math, statistics
from pathlib import Path

def stats(rows,hz):
    if len(rows)<2:
        return {'samples':len(rows),'timing':None}
    us=[int(r['us']) for r in rows]
    gaps=[(b-a)/1000 for a,b in zip(us,us[1:])]
    if min(gaps)<0 or us[-1]==us[0] or hz<=0 or not math.isfinite(hz):
        raise ValueError('Invalid clock or frequency')
    budget=1000/hz
    skips=[max(0,math.floor(g/budget+0.5)-1) for g in gaps]
    ordered=sorted(gaps)
    idx=skips.index(max(skips))
    return dict(samples=len(gaps),seconds=(us[-1]-us[0])/1e6,
        mean_ms=statistics.mean(gaps),median_ms=statistics.median(gaps),
        p95_ms=ordered[math.ceil(.95*len(gaps))-1],p99_ms=ordered[math.ceil(.99*len(gaps))-1],
        max_ms=max(gaps),over50ms=sum(g>50 for g in gaps),
        on_budget_fraction=sum(g<=budget for g in gaps)/len(gaps),
        estimated_extra_periods=sum(skips),worst_extra_periods=max(skips),
        worst_after_frame=int(rows[idx]['frame']) if max(skips) else None)

def windows(rows,hz):
    result=[]
    for a,b in zip(rows,rows[1:]):
        t=int(b['us'])
        if t-int(a['us'])<=1e6/hz and b['manual']!='1':
            continue
        start,end=t-10000000,t+2000000
        if result and result[-1][1]>=start:
            result[-1][1]=end
        else:
            result.append([start,end])
    return result

def report(path,hz,out):
    with path.open('r',encoding='ascii',newline='') as f:
        header=next(f).strip()
        if not header.startswith('# steady_us '):
            raise ValueError('Unexpected clock')
        reader=csv.DictReader(f)
        fields=reader.fieldnames
        rows=list(reader)
    ticks=[r for r in rows if r['type']=='tick']
    submits=[r for r in rows if r['type']=='submit']
    if len(ticks)<2 or len(submits)<2 or len(ticks)+len(submits)!=len(rows):
        raise ValueError('Incomplete trace')
    data={'clock':header,'nominal_hz':hz,'displayed_frames':None,'gpu_ms':None,
          'vblank':stats(ticks,hz),'render_pending':stats(submits,hz),
          'vu_fallback_delta':int(ticks[-1]['vu_fallback'])-int(ticks[0]['vu_fallback']),
          'manual_frames':[r['frame'] for r in ticks if r['manual']=='1']}
    groups=windows(ticks,hz)
    data['requested_windows_us']=groups
    out.mkdir(parents=True)
    rows.sort(key=lambda r:int(r['us']))
    k=0
    with (out/'windows.csv').open('w',encoding='ascii',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['group',*fields])
        w.writeheader()
        for row in rows:
            t=int(row['us'])
            while k<len(groups) and groups[k][1]<t:
                k+=1
            if k<len(groups) and groups[k][0]<=t:
                w.writerow(dict(row,group=k))
    (out/'report.json').write_text(json.dumps(data,indent=2),encoding='ascii')
    return data

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('trace',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--hz',type=float,default=60000/1001)
    args=ap.parse_args()
    print(json.dumps(report(args.trace,args.hz,args.output),indent=2))
