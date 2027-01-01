"""Indexed font compiler for TF6. All dimensions refer to native GS texels."""
from functools import lru_cache

# Seven scanlines per letter, most significant bit at the left edge.
# Display caps use broad left stems, square counters and stepped diagonals.
# Order is U+0410 through U+042F, with a separate Yo.
DISPLAY = """
7f 73 73 7f 73 73 73
7f 70 70 7f 73 73 7f
7e 72 72 7f 73 73 7f
7f 70 70 70 70 70 70
3e 36 36 36 36 7f 63
7f 70 70 7e 70 70 7f
6b 6b 3e 1c 3e 6b 6b
7e 06 06 3f 03 03 7f
63 63 67 6f 7b 73 63
22 1c 63 67 6f 7b 73
73 76 7c 78 7c 76 73
3f 3b 3b 3b 3b 3b 73
63 77 7f 6b 63 63 63
73 73 73 7f 73 73 73
7f 73 73 73 73 73 7f
7f 73 73 73 73 73 73
7f 73 73 7f 70 70 70
7f 70 70 70 70 70 7f
7f 1c 1c 1c 1c 1c 1c
73 73 73 7f 03 03 7f
1c 7f 6b 6b 6b 7f 1c
63 77 3e 1c 3e 77 63
66 66 66 66 66 7f 03
73 73 73 7f 03 03 03
6b 6b 6b 6b 6b 6b 7f
6a 6a 6a 6a 6a 7f 03
78 38 38 3f 33 33 3f
63 63 63 7b 6b 6b 7b
70 70 70 7f 73 73 7f
7f 03 03 3f 03 03 7f
6f 6b 6b 7b 6b 6b 6f
7f 63 63 7f 1f 3b 73
"""
caps = [tuple(int(x,16) for x in line.split()) for line in DISPLAY.strip().splitlines()]
assert len(caps)==32 and all(len(c)==7 for c in caps)
face={chr(i+0x410):v for i,v in enumerate(caps)}
face.update({
    '\u0401':(0x36,0,0x7f,0x70,0x7e,0x70,0x7f),
    '1':(0x1c,0x3c,0x1c,0x1c,0x1c,0x1c,0x1c),
    '2':(0x7f,3,3,0x7f,0x70,0x70,0x7f),
    '3':(0x7f,3,3,0x3f,3,3,0x7f),
    '.':(0,0,0,0,0,0x60,0x60),
    '?':(0x7f,0x63,3,0x1f,0x1c,0,0x1c),
    ' ':(0,)*7
})

# Russian menu caps share a baseline at row 12 in the 16-pixel tile.
# Special forms have a two-row accent, wider right stem or descender.
def scanlines(pattern):
    rows=[]
    for run in pattern.split():
        value,_,count=run.partition('*')
        rows.extend([int(value,16)]*int(count or 1))
    return rows

compact = [scanlines(s) for s in """
fff*2 f07*2 fff*2 f07*4
fff*2 f00*2 fff*2 f07*2 fff*2
ffe*2 e0e*2 fff*2 e07*2 fff*2
fff*2 f00*8
3fe*2 38e*5 78e fff*2 e07
fff*2 f00*2 ffe*2 f00*2 fff*2
e67 76e 3fc 1f8 0f0*2 1f8 3fc 76e e67
ffe*2 00e*2 3ff*2 007*2 fff*2
e07 e0f e1f e3f e77 ee7 fc7 f87 f07 e07
000
f07 f0e f1c f38 ff0 ff0 f38 f1c f0e f07
3ff*2 387*5 787 f07*2
e07 f0f f9f fff e77 e27 e07*4
f07*4 fff*2 f07*4
fff*2 f07*6 fff*2
fff*2 f07*8
fff*2 f07*2 fff*2 f00*4
fff*2 f00*6 fff*2
fff*2 0f0*8
f07*4 fff*2 007*2 fff*2
0f0 fff*2 e67*4 fff*2 0f0
f0f 79e 3fc 1f8 0f0*2 1f8 3fc 79e f0f
e1c*8 fff*2 007
f07*4 fff*2 007*4
e67*8 fff*2
ccc*8 fff*2 007
fc0*2 3c0*2 3ff*2 3c7*2 3ff*2
1c07*4 1fe7*2 1ce7*2 1fe7*2
f00*4 fff*2 f07*2 fff*2
fff*2 007*2 3ff*2 007*2 fff*2
e7f*2 e63*2 fe3*2 e63*2 e7f*2
fff*2 e07*2 fff*2 1c7 387 707 e07
""".strip().splitlines()]
compact[9]=compact[8]
assert len(compact)==32 and all(len(r)==10+(i in (4,22,25)) for i,r in enumerate(compact))

def menu(page,mapping):
    cell=page.width//16
    assert cell in (16,24) and page.height==cell*4
    for c,ch in mapping.items():
        code=ord(c)-0x410
        slot=ord(ch)-32
        assert 0<=slot<64 and 0<=code<32
        left,top=cell*(slot%16),cell*(slot//16)
        if cell==16:
            rows=compact[code]
            width=13 if code==27 else 12
            dy=3
            if code==9:
                rows=[0x30c,0x1f8,0]+rows
                dy=0
        else:
            width,rows,dy=letter(code,16)
            rows=rows[:12-dy]+rows[13-dy:]
            if code==9:rows=[rows[0],rows[2],0]+rows[4:]
            dy=0 if code==9 else 3
        dx=(cell-width+1)//2
        glyph=[(x+dx,y+dy) for y,bits in enumerate(rows) for x in range(width)
               if bits & (1<<(width-x-1))]
        assert all(0<=x<cell and 0<=y<cell for x,y in glyph)
        # Keep the outline within its tile, including marks at the top edge.
        page.paste(2,(left,top,left+cell,top+cell))
        for x,y in glyph:
            page.paste(0,(left+max(0,x-1),top+max(0,y-1),
                          left+min(cell,x+2),top+min(cell,y+2)))
        for x,y in glyph:page.putpixel((left+x,top+y),1)

# Twenty-pixel heading caps. Four-pixel uprights and three-pixel bars
# stay the same thickness in the condensed main menu.
def letter(code,w):
    width=w
    full=(1<<w)-1
    stem=15<<(w-4)
    sides=stem|15
    top=[full]*3
    bar=[stem]*3
    pair=[sides]
    dy=0
    if code==0: rows=top+pair*6+top+pair*8
    elif code==1: rows=top+[stem]*5+top+pair*6+top
    elif code==2: rows=[full-1]*3+[stem|30]*5+top+pair*6+top
    elif code==3:
        width=w-1
        rows=[full>>1]*3+[stem>>1]*17
    elif code==4:
        width=w+2
        rows=[(full>>1)<<2]*3+[stem|60]*11+[(stem<<1)|60]*3+[(1<<width)-1]*3+[(stem<<2)|15]*2
    elif code==5: rows=top+[stem]*5+[full-3]*3+[stem]*6+top
    elif code==6:
        rows=scanlines('e387 e387 738e 3b9c 1ff8 0ff0 07e0 03c0*3')
        rows+=rows[::-1]
    elif code==7: rows=[full-1]*3+[30]*5+[full>>2]*3+[15]*6+top
    elif code in (8,9):
        rows=[sides|(31<<k) for k in (0,1,1,2,3,4,4,5,6,7,7,8,9,10,10,11)]
        rows=pair*2+rows+pair*2
        if code==9:
            dy=-4
            rows=[v<<((w-12)//2) for v in (0x70e,0x7fe,0x1f8,0)]+rows
    elif code==10:
        rows=[stem|(31<<k) for k in (0,1,2,3,4,4,5,6,7,8)]
        rows+=rows[::-1]
    elif code==11:
        width=w+1
        rows=[full>>2]*3+[(stem>>2)|15]*12+[(31<<(w-6))|15,(stem>>1)|15,
              (63<<(w-5))|15,(63<<(w-5))|15,(31<<(w-4))|15]
    elif code==12:
        width=17
        rows=scanlines('1e00f*2 1f01f*2 1f83f*2 1fc7f*2 1eeef*2 1e7cf*2 1e10f 1e00f*7')
    elif code==13: rows=pair*8+top+pair*9
    elif code==14: rows=top+pair*14+top
    elif code==15: rows=top+pair*17
    elif code==16: rows=top+pair*6+top+[stem]*8
    elif code==17:
        width=w-1
        rows=[full>>1]*3+[stem>>1]*14+[full>>1]*3
    elif code==18: rows=top+[15<<((w-4)//2)]*17
    elif code==19: rows=pair*8+top+[15]*6+top
    elif code==20: rows=scanlines('03c0*2 ffff*3 f3cf*10 ffff*3 03c0*2')
    elif code==21:
        rows=[(31<<k)|(31<<(w-5-k)) for k in [round(i*(w-5)/18) for i in range(10)]]
        rows+=rows[::-1]
    elif code==22:
        width=w+2
        rows=[sides<<2]*17+[(1<<width)-1]*3+[15]*2
    elif code==23: rows=pair*8+top+[15]*9
    elif code==24: rows=[sides|0x3c0]*17+top
    elif code==25:
        width=w+2
        rows=[(sides|0x3c0)<<2]*17+[(1<<width)-1]*3+[15]*2
    elif code==26: rows=scanlines('fc00*3 3c00*5 3fff*3 3c0f*6 3fff*3')
    elif code==27:
        width=20
        rows=scanlines('f000f*8 fff8f*3 f078f*6 fff8f*3')
    elif code==28: rows=[stem]*8+top+pair*6+top
    elif code==29: rows=top+[15]*5+[full>>2]*3+[15]*6+top
    elif code==30:
        width=19
        rows=scanlines('79fff*3 79e0f*5 7fe0f*3 79e0f*6 79fff*3')
    elif code==31:
        rows=top+pair*5+top+[15|(31<<round(k*(w-5)/8)) for k in range(9)]
    else:raise ValueError(code)
    assert len(rows)+dy in (20,22) and max(rows)<1<<width,code
    return width,rows,dy

def heading(text,limit,condensed=False):
    w=13 if condensed else 16
    glyphs=[letter(ord(c)-0x410,w) if c!=' ' else (6 if condensed else 7,[],0) for c in text]
    gaps=[3]*(len(text)-1)
    for i in range(1,len(text)):
        if text[i] in (chr(0x41b),chr(0x414)) or text[i-1]==chr(0x426):
            gaps[i-1]=1 if condensed else 2
    if limit==222:  # Save / Load uses a wider strip.
        gaps=[gap+1 for gap in gaps]
    width=sum(gaps)+sum(g[0] for g in glyphs)
    ink=set()
    x0=0
    for (span,rows,dy),gap in zip(glyphs,gaps+[0]):
        for y,bits in enumerate(rows):
            for x in range(span):
                if bits & (1<<(span-1-x)):ink.add((x0+x,y+dy))
        x0+=span+gap
    assert width<=limit,(ascii(text),width,limit)
    return width,ink

# Condensed capitals for score-table column headers and the HUD.
narrow = {}
for j,row in enumerate("""
1f 1b 1b 1f 1b 1b 1b
1f 18 18 1f 19 19 1f
1e 1a 1a 1f 19 19 1f
1f 18 18 18 18 18 18
0e 0a 0a 0a 0a 1f 11
1f 18 18 1e 18 18 1f
15 15 0e 04 0e 15 15
1e 02 02 0f 03 03 1f
11 13 13 17 1d 19 11
0a 04 11 13 17 1d 19
19 1a 1c 1e 1b 1b 1b
0f 0b 0b 0b 0b 0b 1b
11 1b 1f 15 11 11 11
1b 1b 1b 1f 1b 1b 1b
1f 1b 1b 1b 1b 1b 1f
1f 1b 1b 1b 1b 1b 1b
1f 1b 1b 1f 18 18 18
1f 18 18 18 18 18 1f
1f 04 04 04 04 04 04
1b 1b 1b 1f 03 03 1f
04 1f 15 15 15 1f 04
11 1b 0e 04 0e 1b 11
12 12 12 12 12 1f 01
1b 1b 1b 1f 03 03 03
15 15 15 15 15 15 1f
15 15 15 15 15 1f 01
1c 08 08 0f 09 09 0f
11 11 11 1d 15 15 1d
18 18 18 1f 19 19 1f
1f 03 03 0f 03 03 1f
17 15 15 1d 15 15 17
1f 13 13 1f 0b 1b 1b
""".strip().splitlines()):
    narrow[chr(0x410+j)]=tuple(int(i,16) for i in row.split())
narrow.update({' ':(0,)*7,'.':(0,0,0,0,0,24,24)})

@lru_cache(None)
def display(text,width,height,headroom=0):
    # Snap stems to whole columns. Distribute the remaining space between
    # glyphs instead of interpolating one rasterized string.
    assert text and all(c in face for c in text),ascii(text)
    cells=[3 if c==' ' else 2 if c=='.' else 7 for c in text]
    gap=max(1,min(round(height*.17),round(width/(6*len(text)))))
    body=width-gap*(len(text)-1)
    font,bit=face,64
    if body<sum(cells):
        font,bit=narrow,16
        cells=[3 if c==' ' else 2 if c=='.' else 5 for c in text]
    assert body>=sum(cells) and height>=7,(ascii(text),width,height)
    pos=0
    ink=set()
    # Reserve accent space for the entire line. Never squeeze just short I.
    accent=chr(0x419) in text
    top=-min(headroom,3)
    start=top+3 if accent else 0
    for i,(c,w) in enumerate(zip(text,cells)):
        x0=round(pos*body/sum(cells))+i*gap
        pos+=w
        x1=round(pos*body/sum(cells))+i*gap
        if c==chr(0x419):
            mid=(x0+x1)//2
            half=min(3,(x1-x0)//2)
            ink.update(((mid-half,top),(mid+half-1,top)))
            ink.update((mid+dx,top+1) for dx in range(1-half,half-1))
            c=chr(0x418)
        for y in range(start,height):
            bits=font[c][((y-start)*7+3)//(height-start)]
            for x in range(x1-x0):
                if bits & (bit>>((x*w+w//2)//(x1-x0))):ink.add((x0+x,y))
    return ink

def title(page,i,text,ranking=False):
    # Sampling extents of the original menu and record-table strips.
    if ranking:
        l,r=[(108,402),(128,383),(69,442)][i]
        color=25
        halo=[(16,4),(10,8),(8,11),(5,15),(4,17),(2,21),(1,24)]
    else:
        l,r=8,[198,270,322,167,230,297,284,234][i]
        color=28
        halo=[(16,6),(10,10),(8,12),(5,16),(4,18),(2,23),(1,26)]
    width,glyph=heading(text,r-l,not ranking and i==0)
    x0=(l+r-width)//2
    y0=i*32+5
    page.paste(1,(0,32*i,page.width,32*i+32))
    # Match the blue falloff in the selected TIM2 palette without modifying
    # any palette entries or sampling a neighboring title.
    px=page.load()
    for dist,col in halo:
        for dx in range(-4,5):
            for dy in range(-4,5):
                if dx*dx+dy*dy!=dist:continue
                for x,y in glyph:
                    if 0<=5+y+dy<32:px[x0+x+dx,y0+y+dy]=col
    for x,y in glyph:px[x0+x,y0+y]=color

def label(page,box,text,fg,bg=None,size=16,center=False,outline=None):
    x,y,w,h=box
    if bg is not None:page.paste(bg,(x,y,x+w,y+h))
    height=max(7,min(h-2,round(size*.76)))
    limit=w-2
    count=sum(3 if c==' ' else 2 if c=='.' else 7 for c in text)
    width=min(limit,max(count+len(text)-1,round((count+len(text)-1)*height/7)))
    ink=display(text,width,height,max(0,(h-height)//2-1))
    x+= (w-width)//2 if center else 1
    y+= (h-height)//2
    if outline is not None:
        for i,j in ink:page.paste(outline,(x+i-1,y+j-1,x+i+2,y+j+2))
    for i,j in ink:page.putpixel((x+i,y+j),fg)

# Seven native scanlines, independent of the 11px menu and display caps.
# Bold stems and a single-pixel crossbar leave at least two clear rows.
micro = [scanlines(s) for s in """
3f 33 33 3f 33 33 33
3f 30 30 3f 33 33 3f
3e 36 36 3f 33 33 3f
3f 30 30 30 30 30 30
1e 1a 1a 1a 1a 3f 21
3f 30 30 3e 30 30 3f
2d 2d 1e 0c 1e 2d 2d
3e 06 06 1f 03 03 3f
31 33 37 3f 3b 33 23
12 0c 33 37 3f 3b 33
33 36 3c 38 3c 36 33
1f 1b 1b 1b 1b 1b 33
33 3f 3f 2d 21 21 21
33 33 33 3f 33 33 33
3f 33 33 33 33 33 3f
3f 33 33 33 33 33 33
3f 33 33 3f 30 30 30
3f 30 30 30 30 30 3f
3f 0c 0c 0c 0c 0c 0c
33 33 33 3f 03 03 3f
0c 3f 2d 2d 2d 3f 0c
33 33 1e 0c 1e 33 33
32 32 32 32 32 3f 03
33 33 33 3f 03 03 03
2d 2d 2d 2d 2d 2d 3f
2a 2a 2a 2a 2a 3f 03
38 18 18 1f 1b 1b 1f
31 31 31 3d 35 35 3d
30 30 30 3f 33 33 3f
3f 03 03 1f 03 03 3f
2f 29 29 39 29 29 2f
3f 33 33 3f 0f 1b 33
""".strip().splitlines()]
micro[9]=micro[8]
assert len(micro)==32 and all(len(r)==7 for r in micro)

def shape(text,span,height,gap=1):
    # Fit each glyph separately, with a shared baseline and equal stems.
    n=len(text)
    advances=[3 if c==' ' else 6 for c in text]
    body=span-(n-1)*gap
    total=sum(advances)
    assert body>=total and height>=7,(ascii(text),span,height)
    ink=set()
    cursor=0
    for i,(c,units) in enumerate(zip(text,advances)):
        x0=i*gap+round(cursor*body/total)
        cursor+=units
        width=i*gap+round(cursor*body/total)-x0
        if c==' ':continue
        k=ord(c)-0x410
        if c.isdigit():
            rows=face[c]
            bits=7
        elif height<=8:
            rows=micro[k]
            bits=6
        elif height<=13 and width<=16:
            rows=compact[k]
            bits=13 if k==27 else 12
        else:
            bits,rows,_=letter(k,16)
        for y in range(height):
            row=rows[(y*len(rows)+len(rows)//2)//height]
            for x in range(width):
                if row & (1<<(bits-1-(x*bits+bits//2)//width)):
                    ink.add((x0+x,y))
    return ink

def paint(page,box,ink,origin,fg,halo=()):
    l,t,w,h=box
    ox,oy=origin
    pix=page.load()
    assert all(l<=ox+x<l+w and t<=oy+y<t+h for x,y in ink)
    for dist,col in halo:
        for dx in range(-dist,dist+1):
            for dy in range(-dist,dist+1):
                if dx*dx+dy*dy>dist*dist or dx*dx+dy*dy<=(dist-1)**2:continue
                for x,y in ink:
                    x+=ox+dx
                    y+=oy+dy
                    if l<=x<l+w and t<=y<t+h:pix[x,y]=col
    for x,y in ink:pix[ox+x,oy+y]=fg

def strip(page,box,text,span,height,bg,fg,halo=(),gap=1,align='center'):
    l,t,w,h=box
    assert span<=w and height<=h
    if bg is not None:page.paste(bg,(l,t,l+w,t+h))
    dx=(w-span)//2 if align=='center' else w-span if align=='right' else 0
    paint(page,box,shape(text,span,height,gap),(l+dx,t+(h-height)//2),fg,halo)

def rank_label(page,box,text):
    l,t,w,h=box
    # Center on the original 7px cap line, keeping the blue separator clear.
    strip(page,(l,t,w,h),text,min(w,8*len(text)-1),7,2,255,[(2,87),(1,140)])


def course_name(page,box,text):
    # The interior and the white edge are separate in the course atlas.
    # Work on a 21 x 12 grid so horizontal strokes stay readable after AA.
    l,t,w,h=box
    page.paste(96,(l,t,l+w,t+h))
    glyphs={0:'fffff*3 f000f*2 fffff*2 f000f*5',
            3:'fffff*3 f0000*9',
            4:'1fff8*2 1e078*5 3c078 fffff*2 f000f*2',
            5:'fffff*2 f0000*3 ffffc*2 f0000*3 fffff*2',
            6:'e0f07 70f0e 38f1c 1cf38 0fff0 07fe0',
            8:'f000f f003f f00ff f03ff f0fef f3f8f ffe0f ff80f fe00f f800f f000f*2',
            10:'f001f f007c f01f0 f07c0 f1f00 ffc00',
            11:'1ffff*3 1e00f*6 3e00f fc00f f800f',
            12:'f000f f801f fc03f fe07f ff0ff f7fef f3fcf f1f8f f0f0f f000f*3',
            13:'f000f*5 fffff*2 f000f*5',
            14:'fffff*3 f000f*6 fffff*3',
            15:'fffff*3 f000f*9',
            19:'f000f*5 fffff*2 0000f*3 fffff*2',
            31:'fffff*2 f000f*3 fffff*2 00f8f 03e0f 0f80f 3e00f f800f'}
    span=26*len(text)-6
    ink=set()
    for i,c in enumerate(text):
        n=ord(c)-0x410
        rows=scanlines(glyphs[n])
        if len(rows)==6:rows+=rows[::-1]
        assert len(rows)==12
        for y,bits in enumerate(rows):
            for x in range(20):
                if bits & (1<<(19-x)):ink.add((26*i+x,y))
    paint(page,box,ink,(l+(w-span)//2,t+4),37,[(3,217),(2,255),(1,255)])

def stage_order(page,i,text):
    top=3+i*112
    width=8*len(text)-1
    ink=shape(text,width,7)
    cursor=0
    body=width-len(text)+1
    units=sum(3 if c==' ' else 6 for c in text)
    for j,c in enumerate(text):
        if c==chr(0x419):
            x=j+round(cursor*body/units)
            ink.update((x+k,-3) for k in (1,2,4,5))
            ink.update((x+k,-2) for k in (2,3,4))
        cursor+=3 if c==' ' else 6
    page.paste(0,(344,top,444,top+14))
    paint(page,(344,top,100,14),ink,(344+(100-width)//2,top+3),255,[(1,1)])

# Eight scanlines plus a two-row accent and a blank separator.
course_caps = {
    0:'ff*2 c3*2 ff c3*3',
    2:'fe*2 c6 ff c3*2 ff*2',
    3:'ff*2 c0*6',
    4:'7e*2 66*3 ff*2 c3',
    5:'ff*2 c0 fe c0*2 ff*2',
    6:'333 1b6 0fc 078 078 0fc 1b6 333',
    7:'fe*2 06 3f 03*2 ff*2',
    8:'c3 c7 cf df fb f3 e3 c3',
    13:'c3*3 ff*2 c3*3',
    14:'ff*2 c3*4 ff*2',
    15:'ff*2 c3*6',
    16:'ff*2 c3*2 ff c0*3',
    17:'ff*2 c0*4 ff*2',
    19:'c3*3 ff 03*2 ff*2',
    23:'c3*3 ff 03*4',
    24:'333*6 3ff*2',
    27:'303*3 3f3 333*2 3f3*2',
    28:'c0*3 ff c3*2 ff*2',
    31:'ff*2 c3 ff 1b 33 63 c3'
}

def course_caption(page,i,text):
    y=193+96*i
    l,r=70,200
    ink=set()
    x=0
    for c in text:
        if c==' ':
            x+=5
            continue
        k=ord(c)-0x410
        if k==9:
            ink.update((x+j,0) for j in (1,2,5,6))
            ink.update((x+j,1) for j in (2,3,4,5))
            k=8
        rows=scanlines(course_caps[k])
        width=10 if k in (6,24,27) else 8
        assert len(rows)==8 and max(rows)<1<<width
        for j,row in enumerate(rows):
            ink.update((x+col,j+3) for col in range(width) if row & (1<<(width-col-1)))
        x+=width+1
    width=x-1
    assert width<=r-l,ascii(text)
    page.paste(96,(l,y,r,y+12))
    paint(page,(l,y,r-l,12),ink,(r-width,y),255,[(1,151)])
