"""Rebuild a private, hash-checked offline IOP profile from the local disc."""
import shutil, subprocess, uuid
from translate import ROOT, FORK, checked, require
from bench import run

EXPECTED='35afeb53adfad0c57cc67f877bf1fac0dcc45bc42b2187c13a9868c0254b027a'
def install():
    dst=FORK/'generated/tf6/tf6_iop.cpp'
    if not dst.exists():
        # Build the desktop runner first. Never ship a profile from another disc.
        host=FORK/'build/tf6-vk'
        require((host/'CMakeCache.txt').exists(),'Configure Vulkan as in docs/BUILD.md')
        subprocess.run(['ninja','-C',host,'-j','6','ps2run'],check=True)
        name='r5-iop-'+uuid.uuid4().hex
        run(name,16500,True,{'TF6_TRAIN_IOP':dst.name})
        src=ROOT/'artifacts'/name/dst.name
        checked(src,EXPECTED)
        shutil.copyfile(src,dst)
    checked(dst,EXPECTED)
    require(dst.read_text('ascii').count('ps2::iop::live::bind_static(')==297,'Missing IOP entries')

if __name__=='__main__':
    install()
