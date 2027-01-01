"""Check a patched checkout without an ISO, console or compiler."""
from build import FORK,ROOT,launch,require,git
from audit import shaders
from log5 import analyze
import ast,re

tree='741b554af98d2638895ae96965a74cf8a949db13'
require(git('rev-parse','HEAD^{tree}')==tree,'Run scripts/adapt.py at the pinned parent first')
require(not git('status','--porcelain','-uno'),'Unexpected changes in runtime')
for p in (ROOT/'scripts').iterdir():
    if p.is_file():
        require(p.name.isascii() and not re.search(rb'[^\x09\x0a\x0d\x20-\x7e]',p.read_bytes()),p.name)
        if p.suffix=='.py':ast.parse(p.read_text('ascii'),filename=p.name)
for p in (ROOT/'profiles').glob('*.ini'):
    launch(p.stem)
for name in ['quick79','measure79','intro79','gpu79','light79']:
    cfg=launch(name).splitlines()
    require('--memcard' not in cfg and all(k in cfg for k in ('TF6_PAGES=1','TF6_IDS=1','TF6_SAVE=1','TF6_AA=1','PS2_PRESENT_SKIP=0')),name)
require(launch('quick79')==launch('quick')+'TF6_PAGES=1\nTF6_IDS=1\n','Reference settings')
require(analyze('[tf6] cached pages jobs=1 bytes=8192 converted=8192')['last_page_sample']['jobs']==1,'Counters')
require((ROOT/'scripts/reports.txt').read_text('ascii').count('\n#\n')==14,'Text input')
shaders()
print('PASS source, runtime tree, profiles, AA and cached page counters')
