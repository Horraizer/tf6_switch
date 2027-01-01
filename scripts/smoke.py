"""Check a patched checkout without an ISO, console or compiler."""
from build import FORK,ROOT,launch,require,git
from audit import shaders
from log5 import analyze
import ast,re

tree='81e9319adb302731d57ccb3b6ac7b5110c6b281d'
require(git('rev-parse','HEAD^{tree}')==tree,'Run scripts/adapt.py at the pinned parent first')
require(not git('status','--porcelain','-uno'),'Unexpected changes in runtime')
for p in (ROOT/'scripts').iterdir():
    if p.is_file():
        require(p.name.isascii() and not re.search(rb'[^\x09\x0a\x0d\x20-\x7e]',p.read_bytes()),p.name)
        if p.suffix=='.py':ast.parse(p.read_text('ascii'),filename=p.name)
for p in (ROOT/'profiles').glob('*.ini'):
    launch(p.stem)
for name in ['play88','play87','particles86','fx85','measure84','quick79','measure79','intro79','gpu79','light79']:
    cfg=launch(name).splitlines()
    require('--memcard' not in cfg and all(k in cfg for k in ('TF6_PAGES=1','TF6_IDS=1','TF6_SAVE=1','TF6_AA=1','PS2_PRESENT_SKIP=0')),name)
require(launch('quick79')==launch('quick')+'TF6_PAGES=1\nTF6_IDS=1\n','Reference settings')
require(analyze('[tf6] cached pages jobs=1 bytes=8192 converted=8192')['last_page_sample']['jobs']==1,'Counters')
require((ROOT/'scripts/reports.txt').read_text('ascii').count('\n#\n')==14,'Text input')
require(launch('play87')==launch('fx86').replace('TF6_FPS=1','TF6_FPS=0'),'Hidden FPS')
require('TF6_PARTICLES=1' in launch('play87') and 'TF6_EFFECT_SHADER=1' in launch('play87'),'R86 effect paths')
require(launch('play88')==launch('play87')+'TF6_PALETTES=1\n','R90 palette retention')
import ru88, font89
require(len(ru88.ru['reports'])==15 and len(ru88.ru['stage'])==6,'Russian locale')
shaders()
print('PASS source, runtime tree, profiles, AA and cached page counters')
