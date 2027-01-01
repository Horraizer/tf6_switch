"""Switch button glyphs for the TF6 controller legend, at native UI resolution."""

# Each 24x24 cell is sampled as a 16x16 face cap or a 24x16 shoulder.
# Use the existing grayscale entries so the game's fade and highlight work.
GLYPHS = {
    'A': (0x3c,0x7e,0xe7,0xc3,0xc3,0xff,0xff,0xc3,0xc3),
    'B': (0xfc,0xfe,0xc7,0xc6,0xfc,0xc6,0xc7,0xfe,0xfc),
    'X': (0xc3,0xe7,0x66,0x3c,0x18,0x3c,0x66,0xe7,0xc3),
    'Y': (0xc3,0xc3,0x66,0x66,0x3c,0x18,0x18,0x18,0x18),
    'L': (0x60,0x60,0x60,0x60,0x60,0x60,0x60,0x7e,0x7e),
    'R': (0x7c,0x7e,0x63,0x63,0x7e,0x7c,0x6c,0x66,0x63),
    'Z': (0x7e,0x7e,0x06,0x0c,0x18,0x30,0x60,0x7e,0x7e),
}

def controller_cells(page):
    if page.size != (256,64):
        raise ValueError('Unexpected BOOT_BUTTON layout')
    # SDL uses positional button names. The Switch physical labels are
    # A on the right, B below, X above and Y on the left.
    for i,caption in enumerate(('A','B','X','Y','L','ZL','R','ZR')):
        origin = 48 + 24*i
        for y in range(24):
            for x in range(24):
                dx,dy = x-11.5,y-11.5
                if i < 4:
                    edge = 8 - (dx*dx+dy*dy)**0.5
                else:
                    # Round the outside edge of each shoulder cap.
                    sign = -1 if i < 6 else 1
                    u = sign*dx
                    edge = min(11+u,6.5-abs(dy),11-u)
                    if u > 5 and dy < -0.5:
                        edge = min(edge,6-((u-5)**2+(dy+0.5)**2)**0.5)
                shade = 0 if edge < 0 else 9 if edge < 0.75 else 204 if edge < 1.15 else 255
                page.putpixel((origin+x,y),shade)
        for j,glyph in enumerate(caption):
            x0 = origin+12-4*len(caption)+8*j
            for y,bits in enumerate(GLYPHS[glyph]):
                for x in range(8):
                    if bits & (128 >> x):
                        page.putpixel((x0+x,7+y),9)
