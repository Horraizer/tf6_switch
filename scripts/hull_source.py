from pathlib import Path
import sys,struct,numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import ggx
from assets91 import verify
assets=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'artifacts/r91-host/assets'
verify(assets)
d=root/'artifacts/r101-dev'
d.mkdir(exist_ok=True)
def archive(name):
 return {k:ggx.unpack(b,s) if z else b[:s] for k,s,z,b in ggx.files((assets/'DATA'/(name+'.BIN')).read_bytes()) if k.endswith((b'.GMO',b'.TM2'))}
menu=archive('MENU')
def parse(b):
 i=72
 out=[]
 for j in range(struct.unpack_from('<I',b,36)[0]):
    n=struct.unpack_from('<I',b,i+4)[0]
    v=np.frombuffer(b,'<f4',n*12,i+20).reshape(-1,12)
    i+=20+48*n
    for k in range(n-2):
        a=v[[k+(k%2),k+1-(k%2),k+2]]
        p=a[:,[0,2,1]].copy()
        p[:,1]*=-1
        if np.linalg.norm(np.cross(p[1]-p[0],p[2]-p[0]))<1e-7:continue
        out.append(np.column_stack((a[:,10:],p)))
 return np.array(out,np.float32)
def model(idx,high):
 key=f'PLAYER0{idx}'
 a=menu if high else archive(key)
 return parse(next(r for k,r in a.items() if k.endswith(b'GMO') and k.startswith(key.encode() if high else b'TF6_')))

for idx in [1,2,3]:
    for h in (0,1):
        np.save(d/f'source{idx}-{h}.npy',model(idx,h))
    tex=next(r for k,r in archive(f'PLAYER0{idx}').items() if k.startswith(b'TF6_') and k.endswith(b'.TM2'))
    np.save(d/f'color{idx}.npy',np.asarray(ggx.render(tex)))
