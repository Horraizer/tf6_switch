"""Regenerate only the TF6-specific parts of the local private build."""
from translate import *
import shutil
from ggx import catalog,unpack,render
from PIL import Image,ImageDraw,ImageFont
import re,struct,textwrap
gen=FORK/'generated/tf6'
base=ROOT/'artifacts'
def vector():
    extra='7B6F3FD151023587_02D0.bin'
    sha='ac87746d99943040a58be1dc2a455e8ad4d7764f593e03a0638e9bff0b5f9105'
    target=GAME/'vu1'/extra
    if not target.exists():
        # Another entry into the exact same 16 KiB microcode, confirmed on stage 2.
        source=GAME/'vu1/ABE46620F0757B0B_0108.bin'
        checked(source,sha)
        shutil.copyfile(source,target)
    checked(target,sha)
    recipe=(GAME/'vu1.txt').read_text()
    if '7b6f3fd151023587' not in recipe.lower():
        recipe=recipe.rstrip()+'\n7b6f3fd151023587 000002d0 '+sha+' 00004000 tf6\n'
    table=base/'r4-vu1.txt'
    table.write_bytes(recipe.encode('ascii'))
    subprocess.run([FORK/'build/tools/vurecomp.exe',GAME/'vu1',gen,'--vu0-dir',GAME/'vu0','--elf',GAME/'disc'/BOOT,
                    '--recipes',table,'--fp-exact',FORK/'recomp/vu_exact_keys.txt'],check=True)
    require('7B6F3FD151023587' in (gen/'vu1_table.cpp').read_text(),'Extra VU missing')
    from vu_order import normalize
    normalize(gen)

def inject(path,anchor,replace):
    s=path.read_text()
    if replace in s:return
    require(s.count(anchor)==1,'Unknown source '+str(path))
    path.write_bytes(s.replace(anchor,replace).encode('ascii'))
def wide():
    checked(GAME/'disc'/BOOT,ELF)
    b=(GAME/'disc'/BOOT).read_bytes()
    require(b[0x32e9c:0x32ea4].hex()=='803f023c8000a2c7','Unexpected projection')
    # Arapapa, SLPM-55096_B5C43B61, X-Fov. Never apply the optional zoom.
    p=gen/'unit_000C.cpp'
    anchor='L_00132E18:\n'
    s=p.read_text()
    i=s.index(anchor)
    old='static_cast<std::int32_t>(0x3F800000u)'
    previous='static_cast<std::int32_t>(ps2::g_options.widescreen ? 0x3F400000u : 0x3F800000u)'
    new=previous.replace('ps2::g_options.widescreen','tf6::aspect::project(ps2::g_options.widescreen)')
    if new not in s[i:i+350]:
        source=previous if previous in s[i:i+350] else old
        require(source in s[i:i+350],'No compiled projection')
        prefix='#include "ps2/tf6_aspect.hpp"\n'
        if source==old:prefix+='#include "ps2/system.hpp"\n'
        p.write_bytes((prefix+s[:i]+s[i:].replace(source,new,1)).encode('ascii'))

mc=['MEMORY CARD 1','MEMORY CARD 2','PS2 memory card','Checking card...','is not inserted.','is required.','contains save data.','has no save data.','is not formatted.','Save data is corrupt.','Not enough free space.','Saving data...','Loading data...','Card slot 1 is checked first.','Saving requires 100 KB free on','Saving requires a formatted','To save, delete some data from','Auto-save writes progress automatically.','Save complete.','Load complete.','Format complete.','Delete complete.','Auto-save','Save to','Do not remove or change the memory card.','Do not reset or turn off the console.','Formatting the memory card...','Deleting save data...','Could not load data.','Could not save data.','Could not format card.','Could not delete save data.']
mc2=['Start without saving?','Create data?','Overwrite?','Enable auto-save?','Load data?','Format card?','Delete data?','Quit?','Card changed.','Card removed.']
pro=['Can you hear us?','We have waited so long','for our lost wings to return.','The war against Orn never ends.','Countless wings took flight among the stars','and never returned.','Yet we believed','that however long it took, our wings would endure.','Wings from a distant star,','we are with you now.','Let us fly together.','Across the stars, your world is in danger.','Fly, heirs to the dreams of Roy and Carol.']
def font(h):
    return ImageFont.truetype('C:/Windows/Fonts/ARIALNB.TTF',h)
def label(pic,rect,text,fg,bg=None,size=16,center=False,outline=None):
    x,y,w,h=rect
    if bg!=None:pic.paste(bg,(x,y,x+w,y+h))
    if not text:return
    f=font(size)
    mask=Image.new('L',(max(32,int(f.getlength(text))+8),size*2))
    ImageDraw.Draw(mask).text((3,0),text,font=f,fill=255)
    mask=mask.crop(mask.getbbox())
    mask=mask.resize((min(mask.width,w-3),min(mask.height,h-3)),Image.Resampling.LANCZOS)
    mask=mask.point(lambda i:255 if i>95 else 0)
    x+= (w-mask.width)//2 if center else 1
    y+=(h-mask.height)//2
    if outline!=None:
        for dx,dy in [(1,0),(0,1),(1,1),(-1,0),(0,-1)]:
            pic.paste(outline,(x+dx,y+dy),mask)
    pic.paste(fg,(x,y),mask)
def patch_texture(name,raw):
    _,clut,im,head,n,_,_,_,pix,w,h=struct.unpack_from('<3IHH4BHH',raw,16)
    require(head==48 and pix in (4,5) and im==w*h*(1 if pix==5 else .5),name)
    data=raw[64:64+im]
    if pix==4:data=bytes(j for i in data for j in (i&15,i>>4))
    p=Image.frombytes('L',(w,h),data)
    if name=='BOOT_BUTTON':
        from buttons87 import controller_cells
        controller_cells(p)
        for i,caption in enumerate(('MOVE','SELECT','OK','BACK')):
            label(p,(64*i,24,64,16),caption,255,66,14,True,9)
    elif name=='BOOT_MC':
        for i,line in enumerate(mc):
            end=256 if i<13 else 360 if i<24 else 512
            row=p.crop((0,i*16,end,i*16+16))
            width=max(x for x in range(row.width) if min(row.crop((x,0,x+1,16)).get_flattened_data())<15)+1
            label(p,(0,16*i,width,16),line,13,15,16,False,6)
        for i,line in enumerate(mc2):
            row=p.crop((256,i*16,512,i*16+16))
            width=max(x for x in range(row.width) if min(row.crop((x,0,x+1,16)).get_flattened_data())<15)+1
            label(p,(256,i*16,width,16),line,13,15,16,False,6)
        label(p,(360,208,32,16),'EXIT',13,15,14,False,6)
    elif name=='MENU_SELECT_PARTS0':
        for i in range(3):label(p,(230,173+96*i,33,34),str(i+1),255,96,29,True,1)
    elif name=='GAME_CLEAR_1':
        for x in range(252,528):
            p.paste(p.getpixel((x,34)),(x,35,x+1,65))
        label(p,(252,35,276,30),'MISSION COMPLETE',255,None,25,True,0)
    elif '_START_G' in name:
        label(p,(0,31,256,65),'STAGE 0'+name[-1],255,0,46,True,73)
    elif '_BOSS_E' in name:
        side=Image.new('L',(h,w),0)
        label(side,(0,0,h,w),['GARGOYLE PERFECT','FLAME MAIDEN','CHERUB PURPLE','BARBARIC BERSERK BEAST','VASTEEL NOCHT','ORN EMPEROR'][int(name[-1])-1],66,None,40,True,48)
        p=side.transpose(Image.Transpose.ROTATE_270)
    elif name.startswith('PRO_WORD'):
        gap=39.2 if pix==5 else 18
        p.paste(23 if pix==5 else 15,(0,0,w,h))
        for i,line in enumerate(pro):
            label(p,(0,round(i*gap),w,int(gap)),line,0,None,28 if pix==5 else 17,True)
    elif name=='EVENT_EVENT_BG':
        for i,t in enumerate(['October 30, 2008','Scheduled release','JPY 5,800 (JPY 6,090 incl. tax)']):
            label(p,(96,229+i*36,448,36),t,246,255,26,True)
    elif name.startswith('REPORT_REPORT'):
        index=int(name[-2:])-1
        lines=(ROOT/'scripts/reports.txt').read_text().strip().split('\n#\n')[index].splitlines()
        color=[7,9,10,10,7,9,8,9,9,9,10,9,9,10,10][index]
        p.paste(15,(23,0,w-23,h))
        for sz in range(18,11,-1):
            f=font(sz)
            rows=[]
            for paragraph in lines:
                line=''
                for word in paragraph.split():
                    if f.getlength(line+' '+word)>432:
                        rows.append(line)
                        line=''
                    line=(line+' '+word).strip()
                rows.extend([line,''])
            if len(rows)*(sz+1)<=h-32:break
        require(sz>=12 and len(rows)*(sz+1)<=h-24,'Overflow '+name)
        for j,t in enumerate(rows):
            if t:label(p,(34,16+j*(sz+1),444,sz+1),t,color,None,sz)
    else:raise ValueError(name)
    new=p.tobytes()
    if pix==4:new=bytes(x|(y<<4) for x,y in zip(new[::2],new[1::2]))
    require(len(new)==im and new!=raw[64:64+im],name)
    return new

def pack(old,new):
    # Byte runs with a skip count. Tests reconstruct the full plane before emitting.
    pos=0
    out=bytearray()
    for m in re.finditer(rb'(.)\1{0,254}',new,re.DOTALL):
        a,b=m.span()
        if old[a:b]==new[a:b]:continue
        while a-pos>65535:
            out+=struct.pack('<HBB',65535,0,0)
            pos+=65535
        out+=struct.pack('<HBB',a-pos,b-a,new[a])
        pos=b
    test=bytearray(old)
    j=0
    for skip,count,value in struct.iter_unpack('<HBB',out):
        j+=skip
        test[j:j+count]=bytes([value])*count
        j+=count
    require(bytes(test)==new,'Bad encoded texture')
    return out
def english():
    selected=[]
    payload=[]
    d=base/'en'
    d.mkdir(exist_ok=True)
    for name,size,fmt,src in catalog():
        if not re.fullmatch('BOOT_BUTTON|BOOT_MC|MENU_SELECT_PARTS0|PRO_WORD[12]|GAME_CLEAR_1|STAGE0._START_G.|BOSS..?_BOSS_E.|EVENT_EVENT_BG|REPORT_REPORT..',name):continue
        require(fmt==1,'Not BPE '+name)
        raw=unpack(src,size)
        new=patch_texture(name,raw)
        pic=render(raw[:64]+new+raw[64+len(new):])
        pic.save(d/(name+'.png'))
        key=2166136261
        for byte in raw:key=(key^byte)*16777619&0xffffffff
        buf=pack(raw[64:64+len(new)],new)
        start=len(payload)
        payload.extend(buf)
        selected.append((size,key,start,len(payload),name))
    require(len(selected)==34,'Unexpected number of assets '+str(len(selected)))
    require(len({r[:2] for r in selected})==len(selected),'Identification collision')
    print('English',len(selected),'pages',len(payload),'packed bytes')
    path=gen/'tf6_en.hpp'
    body=['#pragma once','#include "ps2/memory.hpp"','#include <cstdlib>','#include <cstdio>','#include <cstring>',
          'namespace tf6_en {','struct Page { unsigned size, hash, begin, end; const char *name; };',
          'static const Page pages[] = {']
    body+=['    {%du,0x%08xu,%du,%du,"%s"},'%p for p in selected]
    body+=['};','static const unsigned char runs[] = {']
    body+=[','.join(map(str,payload[i:i+64]))+',' for i in range(0,len(payload),64)]
    body+=['};',(ROOT/'scripts/en_hook.inc').read_text()]
    data=('\n'.join(body)+'\n').encode('ascii')
    if not path.exists() or path.read_bytes()!=data:path.write_bytes(data)
    p=gen/'unit_000B.cpp'
    inject(p,'#include "units.hpp"','#include "units.hpp"\n#include "tf6_en.hpp"')
    inject(p,'L_0012FF08:\n','L_0012FF08:\n    tf6_en::apply(c.r[19].w[0], c.r[16].w[0]);\n')
if __name__=='__main__':
    vector()
    wide()
    english()
