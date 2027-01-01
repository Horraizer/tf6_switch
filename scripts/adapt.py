"""Install only the source adaptation in a clean local fork."""
from translate import FORK, ROOT, require
import subprocess

def git(*args):
    return subprocess.check_output(['git',*args],cwd=FORK).decode('ascii').strip()

if __name__=='__main__':
    require(git('rev-parse','HEAD')=='f7b7c20483ada94bd8c04d3c471853e9f2730561','Wrong parent')
    require(not git('status','--porcelain'),'Need a clean fork')
    patch=ROOT/'scripts/runtime.patch'
    git('apply','--check','--index',patch)
    git('apply','--index',patch)
    require(git('write-tree')=='6a0cc14ca3c555de8a2f2ce70580b27d604a8932','Tree mismatch')
    git('commit','-m','Adapt Switch runtime for TF6')
    print(git('rev-parse','HEAD'))
