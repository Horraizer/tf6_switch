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
import ru88,font89
from ru88 import ru
def patch_texture(name,raw,russian=False):
    _,clut,im,head,n,_,_,_,pix,w,h=struct.unpack_from('<3IHH4BHH',raw,16)
    require(head==48 and pix in (4,5) and im==w*h*(1 if pix==5 else .5),name)
    data=raw[64:64+im]
    if pix==4:data=bytes(j for i in data for j in (i&15,i>>4))
    p=Image.frombytes('L',(w,h),data)
    def caption(*args):
        msg=args[2]
        if russian and msg.isupper() and all(c in font89.face for c in msg):
            return font89.label(*args)
        return label(*args)
    if name.startswith('BOOT_FONT'):
        font89.menu(p,ru88.mapping)
    elif name=='TITLE_MENU_2':
        for i,t in enumerate(ru['title']):font89.title(p,i,t)
    elif name=='REPORT_NOT_FOUND':
        caption(p,(0,0,w,h),'\u041d\u0415\u0422 \u0414\u0410\u041d\u041d\u042b\u0425',0,1,46,True)
    elif name=='RANK_RANK_2':
        for i,t in enumerate(('\u0422\u0410\u0411\u041b\u0418\u0426\u0410 \u0420\u0415\u041a\u041e\u0420\u0414\u041e\u0412','\u041b\u0423\u0427\u0428\u0415\u0415 \u0412\u0420\u0415\u041c\u042f','\u0420\u0415\u041a\u041e\u0420\u0414\u042b \u041d\u0415\u041e')):
            font89.title(p,i,t,True)
    elif name=='RANK_RANK':
        for x,y,width,t in [(0,2,54,'\u041a\u041e\u0420\u0410\u0411\u041b\u042c'),(0,18,75,'\u0421\u041b\u041e\u0416\u041d\u041e\u0421\u0422\u042c'),(154,2,34,'\u041c\u0415\u0421\u0422\u041e'),(201,2,43,'\u041e\u0427\u041a\u0418'),(154,18,43,'\u042d\u0422\u0410\u041f'),(201,18,43,'\u0418\u041c\u042f'),(154,34,34,'\u0412\u0420\u0415\u041c\u042f')]:
            font89.rank_label(p,(x,y,width,11),t)
    elif name=='GAME_TF6_STATUS':
        for x,y,width,t in [(212,9,59,'\u0421\u041a\u041e\u0420.'),(79,57,60,'\u041e\u0427\u041a\u0418'),(176,78,49,'\u0416\u0418\u0417\u041d\u0418'),(144,217,49,'\u0412\u0420\u0415\u041c\u042f'),(240,238,49,'\u0416\u0418\u0417\u041d\u0418')]:
            for j in range(y,y+14):p.paste(p.getpixel((x-1,j)),(x,j,x+width,j+1))
            caption(p,(x,y,width,14),t,255,None,14,True,0)
    elif name=='GAME_SIGNAL_DANGER':
        caption(p,(4,38,148,27),'\u0421\u0415\u0420\u0414\u0426\u0415 \u0421\u0422\u0420\u0410\u0416\u0410',14,15,19,True)
        caption(p,(85,204,167,22),'\u0411\u041e\u0415\u0412\u0410\u042f \u041e\u041f\u0415\u0420\u0410\u0426\u0418\u042f',14,15,20,True)

        for y,height,txt in [(80,21,'\u0412\u0420\u0410\u0413'),(101,21,'\u041f\u0420\u0418\u0411\u041b\u0418\u0416\u0410\u0415\u0422\u0421\u042f'),(122,29,'\u0422\u0420\u0415\u0412\u041e\u0413\u0410'),(151,24,'\u0421\u0418\u0413\u041d\u0410\u041b \u041e\u0420\u041d')]:
            caption(p,(5,y,246,height),txt,14,15,height,True,0)
    elif name=='BOOT_BUTTON':
        from buttons87 import controller_cells
        controller_cells(p)
        for i,button in enumerate(('\u0425\u041e\u0414','\u0412\u042b\u0411\u041e\u0420','\u041e\u041a','\u041d\u0410\u0417\u0410\u0414') if russian else ('MOVE','SELECT','OK','BACK')):
            caption(p,(64*i,24,64,16),button,255,66,14,True,9)
    elif name=='BOOT_MC':
        for i,line in enumerate(ru['mc'] if russian else mc):
            end=256 if i<13 else 360 if i<24 else 512
            row=p.crop((0,i*16,end,i*16+16))
            width=max(x for x in range(row.width) if min(row.crop((x,0,x+1,16)).get_flattened_data())<15)+1
            caption(p,(0,16*i,width,16),line,13,15,16,False,6)
        for i,line in enumerate(ru['mc2'] if russian else mc2):
            row=p.crop((256,i*16,512,i*16+16))
            width=max(x for x in range(row.width) if min(row.crop((x,0,x+1,16)).get_flattened_data())<15)+1
            caption(p,(256,i*16,width,16),line,13,15,16,False,6)
        caption(p,(360,208,32,16),('\u0412\u042b\u0425.' if russian else 'EXIT'),13,15,14,False,6)
    elif name=='MENU_SELECT_PARTS0':
        if russian:
            for i,t in enumerate(('\u0412\u042b\u0411\u041e\u0420 \u041c\u0410\u0420\u0428\u0420\u0423\u0422\u0410','\u0412\u042b\u0411\u041e\u0420 \u041a\u041e\u0420\u0410\u0411\u041b\u042f')):
                font89.strip(p,(16,67+i*32,292,27),t,266,20,115,255,[(4,117),(3,119),(2,120),(1,130)],3)
            for i,(a,b,c) in enumerate(zip(('\u0414\u0416\u0423\u041d\u0413\u041b\u0418','\u041f\u041b\u0410\u041c\u042f','\u041e\u041a\u0415\u0410\u041d'),(ru['menu']['RUINED GREEN'],ru['menu']['BIO FLAME'],ru['menu']['EVER BLUE']),('\u041f\u0415\u0420\u0412\u042b\u0419','\u0412\u0422\u041e\u0420\u041e\u0419','\u0422\u0420\u0415\u0422\u0418\u0419'))):
                font89.strip(p,(152,137+96*i,97,18),'\u042d\u0422\u0410\u041f '+str(i+1),89,13,96,255,[(1,111)],2)
                font89.course_name(p,(22,156+96*i,214,20),a)
                font89.course_caption(p,i,b)
                font89.stage_order(p,i,c+' \u0411\u041e\u0419')
            for j in (456,488):font89.strip(p,(303,j,193,16),'\u0412\u042b\u0411\u0415\u0420\u0418\u0422\u0415',166,12,255,1,(),3)
    elif name=='MENU_SELECT_PARTS1':
        for i in range(3):font89.strip(p,(4+80*i,54,72,20),'\u042d\u0422\u0410\u041f',60,11,2,245,[(4,155),(3,173),(2,192),(1,206)],2)
        for i,t in enumerate(('\u041e\u041a?','\u0414\u0410','\u041d\u0415\u0422')):caption(p,(242,3+26*i,65,22),t,245,143,20,True)
    elif '_START_F' in name or '_BOSS_D' in name or '_BOSS_C' in name:
        idx=int(name[-1])-1
        rgba=render(raw)
        ink=next(i for i,col in zip(data,rgba.get_flattened_data()) if min(col)>=248)
        p.paste(0,(0,0,w,h))
        if '_BOSS_C' in name:
            for i,t in enumerate(ru['boss'][idx].split()):caption(p,(0,i*35,w,35),t,ink,None,36,True,14)
        else:
            msg=ru['stage' if '_START_F' in name else 'threat'][idx]
            for i,t in enumerate(msg.split('|')):caption(p,(2,1+17*i,w-4,17),t,ink,None,17,False,14)
    elif name=='GAME_START_E':
        caption(p,(2,89,149,27),'\u0421\u0415\u0420\u0414\u0426\u0415 \u0421\u0422\u0420\u0410\u0416\u0410',252,166,20,True,96)
        caption(p,(1,116,155,36),'\u0412\u042b\u0421\u0428\u0418\u0419 \u041a\u041b\u0410\u0421\u0421 \u0412\u0410\u0421\u0422\u0418\u041b\u042f',252,166,12,True)
    elif name=='GAME_START_D':
        p.paste(0,(0,0,w,h))
        for a,b,t in [(0,52,'\u0411\u041e\u0415\u0412\u0410\u042f \u041e\u041f\u0415\u0420\u0410\u0426\u0418\u042f'),(57,19,'\u0424\u0415\u041d\u0418\u041a\u0421 \u0418 \u041e\u0422\u0420\u042f\u0414 \u0422\u0410\u041d\u0414\u0415\u0420 \u0424\u041e\u0420\u0421'),(76,20,'\u0411\u041e\u0415\u0412\u041e\u0419 \u041c\u041e\u0414\u0423\u041b\u042c \u0412\u0410\u0421\u0422\u0418\u041b\u042f')]:
            caption(p,(4,a,w-12,b),t,255,None,b,True,126)
    elif name=='GAME_CLEAR_2':
        caption(p,(47,66,310,23),'\u0421\u0415\u0420\u0414\u0426\u0415 \u0421\u0422\u0420\u0410\u0416\u0410   \u0411\u041e\u0415\u0412\u0410\u042f \u041e\u041f\u0415\u0420\u0410\u0426\u0418\u042f',255,153,22,True,0)
    elif name=='GAME_CLEAR_1':
        if russian:
            caption(p,(240,3,335,30),'\u042d\u0422\u0410\u041f \u041f\u0420\u041e\u0419\u0414\u0415\u041d',255,46,29,True,0)
            caption(p,(96,66,485,30),'\u041a \u0421\u041b\u0415\u0414\u0423\u042e\u0429\u0415\u041c\u0423 \u042d\u0422\u0410\u041f\u0423',255,46,29,True,0)

        for x in range(252,528):
            p.paste(p.getpixel((x,34)),(x,35,x+1,65))
        caption(p,(252,35,276,30),('\u0417\u0410\u0414\u0410\u041d\u0418\u0415 \u0412\u042b\u041f\u041e\u041b\u041d\u0415\u041d\u041e' if russian else 'MISSION COMPLETE'),255,None,25,True,0)
    elif '_START_G' in name:
        if russian:
            caption(p,(0,0,256,31),['\u0414\u0416\u0423\u041d\u0413\u041b\u0418','\u041f\u041b\u0410\u041c\u042f','\u041e\u041a\u0415\u0410\u041d','\u0421\u0422\u041e\u041b\u0418\u0426\u0410','\u041f\u041e\u0413\u041e\u041d\u042f','\u041a\u0420\u0415\u041f\u041e\u0421\u0422\u042c'][int(name[-1])-1],255,0,20,True,73)

    elif name.startswith('PRO_WORD'):
        gap=39.2 if pix==5 else 18
        p.paste(23 if pix==5 else 15,(0,0,w,h))
        for i,line in enumerate(ru['pro'] if russian else pro):
            label(p,(0,round(i*gap),w,int(gap)),line,0,None,28 if pix==5 else 17,True)
    elif name=='EVENT_EVENT_BG':
        for i,t in enumerate((['30 \u043e\u043a\u0442\u044f\u0431\u0440\u044f 2008 \u0433\u043e\u0434\u0430','\u0414\u0430\u0442\u0430 \u0432\u044b\u0445\u043e\u0434\u0430','5800 \u0438\u0435\u043d (6090 \u0441 \u043d\u0430\u043b\u043e\u0433\u043e\u043c)'] if russian else ['October 30, 2008','Scheduled release','JPY 5,800 (JPY 6,090 incl. tax)'])):
            label(p,(96,229+i*36,448,36),t,246,255,26,True)
    elif name.startswith('REPORT_REPORT'):
        index=int(name[-2:])-1
        lines=(ROOT/'scripts/reports.txt').read_text().strip().split('\n#\n')[index].splitlines()
        if russian:lines=ru['reports'][index].splitlines()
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
    if name.startswith("STAGE") and "_START_G" in name:
        require(new[31*w:]==raw[64+31*w:64+im],"Stage seal changed")
    if name=="MENU_SELECT_PARTS0":
        for i in range(3):
            for y in range(175+96*i,207+96*i):
                a=y*w+230
                require(new[a:a+33]==raw[64+a:64+a+33],"Map seal changed")
    return new

def pack(old,new):
    # Coalesce adjacent edits into literal spans for direct native copies.
    # Only the selected original page is patched, after its full hash check.
    changes=bytes(a!=b for a,b in zip(old,new))
    out=bytearray()
    pos=0
    def emit(a,b,fill):
        nonlocal pos
        while a-pos>65535:
            out.extend(struct.pack('<HH',65535,0))
            pos+=65535
        while a<b:
            n=min(32767,b-a)
            out.extend(struct.pack('<HH',a-pos,n|(32768 if fill else 0)))
            out.extend(new[a:a+(1 if fill else n)])
            a+=n
            pos=a
    for gap in re.finditer(rb'\x01(?:\x00{0,11}\x01)*',changes):
        a,b=gap.span()
        for m in re.finditer(rb'(.)\1{19,}',new[a:b],re.DOTALL):
            start,end=gap.start()+m.start(),gap.start()+m.end()
            emit(a,start,False)
            emit(start,end,True)
            a=end
        emit(a,b,False)
    test=bytearray(old)
    i=pos=0
    while i<len(out):
        skip,token=struct.unpack_from('<HH',out,i)
        a=pos+skip
        n=token&32767
        i+=4
        test[a:a+n]=bytes([out[i]])*n if token&32768 else out[i:i+n]
        i+=1 if token&32768 else n
        pos=a+n
    require(i==len(out) and bytes(test)==new,'Bad encoded texture')
    return out
def english():
    selected=[]
    payload=[]
    d=base/'en'
    d.mkdir(exist_ok=True)
    for name,size,fmt,src in catalog():
        common=re.fullmatch('BOOT_BUTTON|BOOT_MC|PRO_WORD[12]|GAME_CLEAR_1|EVENT_EVENT_BG|REPORT_REPORT..',name)
        extra=re.fullmatch('BOOT_FONT_0[01]|TITLE_MENU_2|GAME_TF6_STATUS|RANK_RANK(_2)?|REPORT_NOT_FOUND|GAME_SIGNAL_DANGER|STAGE0._START_F.|BOSS..?_BOSS_[CD].|GAME_START_[DE]|GAME_CLEAR_2|STAGE0._START_G.|MENU_SELECT_PARTS[01]',name)
        if not (common or extra):continue
        require(fmt==1,'Not BPE '+name)
        raw=unpack(src,size)
        key=2166136261
        for byte in raw:key=(key^byte)*16777619&0xffffffff
        for language in ([1] if extra else [0,1]):
            new=patch_texture(name,raw,language==1)
            pic=render(raw[:64]+new+raw[64+len(new):])
            pic.save(d/(('ru-' if language==1 else '')+name+'.png'))
            buf=pack(raw[64:64+len(new)],new)
            start=len(payload)
            payload.extend(buf)
            selected.append((size,key,start,len(payload),name,language))
    require(len(selected)==79,'Unexpected number of assets '+str(len(selected)))
    require(len({(r[0],r[1],r[-1]) for r in selected})==len(selected),'Identification collision')
    print('EN/RU',len(selected),'pages',len(payload),'packed bytes')
    path=gen/'tf6_en.hpp'
    body=ru88.menu((GAME/'disc'/BOOT).read_bytes())+['#pragma once','#include "ps2/memory.hpp"','#include <cstdlib>','#include <cstdio>','#include <cstring>','#include <vector>','#include <algorithm>',
          'namespace tf6_en {','struct Page { unsigned size, hash, begin, end; const char *name; unsigned language; };',
          'static const Page pages[] = {']
    body+=['    {%du,0x%08xu,%du,%du,"%s",%du},'%p for p in selected]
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
