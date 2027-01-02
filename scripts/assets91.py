"""Extract private TF6 assets and verify the entire logical disc without a second ISO."""
from translate import FORK,BOOT,ISO,ELF,checked,require
import hashlib,re,subprocess,sys
from pathlib import Path

SECTOR=2048
TOTAL=928944
META='disc_meta.bin'
INDEX='disc_manifest.tsv'

def verify(root):
    lines=(root/INDEX).read_text('ascii').splitlines()
    require(lines[0]==f'TOTAL_SECTORS {TOTAL} LAYER1 0','Bad image header')
    cursor=0
    zeros=bytes(1<<20)
    h=hashlib.sha256()
    seen={INDEX,META}
    for line in lines[1:]:
        row=line.split()
        if row[0]=='META':
            _,start,count,offset=row
            size=int(count)*SECTOR
            path=root/META
        else:
            kind,layer,start,size,name,rel=row
            require(kind=='FILE' and layer=='0' and name==rel and rel not in seen,'Bad manifest')
            require(re.fullmatch(r'(?:[A-Z0-9_]+/)*[A-Z0-9_]+\.[A-Z0-9]+',rel),'Unsafe path')
            seen.add(rel)
            path=root/rel
            size=int(size)
            offset=0
            require(path.stat().st_size==size,'Unexpected size '+rel)
        pos=int(start)*SECTOR
        require(cursor<=pos and pos+size<=TOTAL*SECTOR,'Unexpected overlap')
        while cursor<pos:
            part=min(len(zeros),pos-cursor)
            h.update(zeros[:part])
            cursor+=part
        with path.open('rb') as stream:
            stream.seek(int(offset))
            while size:
                chunk=stream.read(min(size,len(zeros)))
                require(chunk,'Truncated '+path.name)
                h.update(chunk)
                size-=len(chunk)
                cursor+=len(chunk)
    require(cursor==TOTAL*SECTOR and h.hexdigest()==ISO,'Asset reconstruction failed')
    require(len(seen)==87 and seen=={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()},'Asset inventory')
    checked(root/BOOT,ELF)
    print('85 resources, directory metadata and all logical sectors verified')

def extract(iso,root):
    checked(iso,ISO)
    entries=subprocess.check_output([sys.executable,'-B',FORK/'scripts/disc.py','list',iso]).decode('ascii')
    rows=sorted((int(s),int(n),path) for line in entries.splitlines() for layer,s,n,path in [line.split()] if layer=='0')
    require(len(rows)==85 and rows[0][0]==372 and sum(p.endswith('.SFD') for _,_,p in rows)==10,'Unknown layout')
    root.mkdir(parents=True)
    lines=[f'TOTAL_SECTORS {TOTAL} LAYER1 0', 'META 0 372 0']
    with iso.open('rb') as image:
        header=image.read(372*SECTOR)
        for start,size,rel in rows:
            require(re.fullmatch(r'(?:[A-Z0-9_]+/)*[A-Z0-9_]+\.[A-Z0-9]+',rel),'Unsafe path')
            path=root/rel
            path.parent.mkdir(exist_ok=True,parents=True)
            image.seek(start*SECTOR)
            with path.open('xb') as dst:
                left=size
                while left:
                    chunk=image.read(min(left,1<<20))
                    require(chunk,'Short input')
                    dst.write(chunk)
                    left-=len(chunk)
            lines.append(f'FILE 0 {start} {size} {rel} {rel}')
        image.seek((TOTAL-1)*SECTOR)
        (root/META).write_bytes(header+image.read(SECTOR))
        lines.append(f'META {TOTAL-1} 1 {len(header)}')
    (root/INDEX).write_bytes(('\n'.join(lines)+'\n').encode('ascii'))
    verify(root)

if __name__=='__main__':
    extract(Path(sys.argv[1]),Path(sys.argv[2]))
