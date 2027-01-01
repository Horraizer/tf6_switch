from translate import ROOT, GAME, FORK, require, checked, ISO
import subprocess, re,sys
from pathlib import Path
import struct
from PIL import Image
def render(raw):
    size,clut,im,head,n,fmt,levels,typ,pix,w,h=struct.unpack_from('<3IHH4BHH',raw,16)
    if pix not in (4,5) or typ not in (1,3):return
    step=2 if typ==1 else 4
    colors=[]
    for i in range(n):
        k=i if n<256 else (i&~24)|((i&8)<<1)|((i&16)>>1)
        pos=16+head+im+k*step
        if step==2:
            c=int.from_bytes(raw[pos:pos+2],'little')
            color=tuple(((c>>j)&31)*255//31 for j in [0,5,10])+(255*(c>>15),)
        else:
            r,g,b,a=raw[pos:pos+4]
            color=(r,g,b,min(255,a*2))
        colors.append(color)
    data=raw[16+head:16+head+im]
    if pix==4:data=bytes(j for i in data for j in (i&15,i>>4))
    pic=Image.frombytes('P',(w,h),data[:w*h])
    pic.putpalette(bytes(x for c in colors for x in c),'RGBA')
    return pic.convert('RGBA')

def unpack(data,size):
    i=0
    out=bytearray()
    while len(out)<size:
        table=[bytes([k]) for k in range(256)]
        code=0
        while code<256:
            count=data[i]; i+=1
            if count>127:
                code+=count-127
                count=0
                if code>=256:break
            for j in range(count+1):
                a=data[i];i+=1
                if a!=code:
                    table[code]=(a,data[i]);i+=1
                code+=1
        n=int.from_bytes(data[i:i+2],'big');i+=2
        assert n>0 and i+n<=len(data),(i,n,len(data),code,len(out))
        def expand(c):
            t=table[c]
            if isinstance(t,tuple):
                t=expand(t[0])+expand(t[1])
                table[c]=t
            return t
        out.extend(b''.join(expand(c) for c in data[i:i+n]))
        i+=n
    assert len(out)==size
    return bytes(out)
def files(b):
    names,n=struct.unpack_from('<II',b,16)
    off=32+32*names
    start=off+24*n
    for j in range(n):
        k,kind,size,packed,fmt,rel=struct.unpack_from('<6I',b,off+j*24)
        key=b[32+k*32:64+k*32].split(b'\0')[0]
        yield key,size,fmt,b[start+rel:start+rel+packed]
def catalog():
    cmd=[sys.executable,'-B',FORK/'scripts/disc.py','list',GAME/'disc.iso']
    with (GAME/'disc.iso').open('rb') as f:
        for l in subprocess.check_output(cmd).decode('ascii').splitlines():
            if 'DATA/' not in l:continue
            _,sector,n,key=l.split()
            f.seek(int(sector)*2048)
            b=f.read(int(n))
            if not b.startswith(b'GGXArchiver1.00'): continue
            for k,size,fmt,src in files(b):
                if k.endswith(b'.TM2'):
                    yield key[5:-4]+'_'+k.decode('ascii').split('\\')[-1][:-4],size,fmt,src
if __name__=='__main__':
    d=ROOT/'artifacts/tim2'
    d.mkdir(exist_ok=True)
    for name,size,fmt,src in catalog():
        if not re.match('STAGE0._START|BOSS..?_BOSS_[CDE]|BOOT|TITLE|MENU|RANK|PRO_|GAME_(BOSS_[AB]|START_|CLEAR|TF6_STATUS)|EVENT|REPORT|END_|OVER_|MOVIE_',name):continue
        raw=unpack(src,size) if fmt else src[:size]
        if not raw.startswith(b'TIM2'): continue
        pic=render(raw)
        if pic:
            print(name,pic.size)
            pic.save(d/(name+'.png'))
