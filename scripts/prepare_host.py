"""Configure the Windows Vulkan runner used for the offline IOP profile."""
from build import ART,FORK,ROOT,SDK,checked,require,git
import os,subprocess,sys,zipfile

def configure():
    require(os.name=='nt' and ROOT.as_posix().isascii() and ' ' not in str(ROOT),'Use an ASCII Windows path without spaces')
    require(git('rev-parse','HEAD^{tree}')=='81e9319adb302731d57ccb3b6ac7b5110c6b281d','Apply the adapter first')
    sdk=ART/'nvk.zip'
    checked(sdk,SDK)
    inc=ART/'portlibs/switch/include'
    if not (inc/'vulkan/vulkan.h').exists():
        with zipfile.ZipFile(sdk) as z:z.extractall(ART)
    require((inc/'vulkan/vulkan.h').is_file(),'Missing Vulkan headers')
    tool=ART/'llvm-mingw-20260908-ucrt-x86_64/bin'
    require((tool/'clang++.exe').is_file(),'Missing LLVM MinGW')
    os.environ['PATH']=os.pathsep.join([str(tool),str(os.path.dirname(sys.executable)),os.environ['PATH']])
    gen=FORK/'generated/tf6'
    require((gen/'unit_000C.cpp').exists(),'Generate the game units first')
    d=FORK/'build/tf6-vk'
    d.mkdir(parents=True,exist_ok=True)
    probe=d/'probe.obj'
    subprocess.run(['clang++','-std=c++20','-O2','-I','runtime/include','-c','runtime/src/gs/gpu/d3d11_probe.cpp','-o',probe],
                   cwd=FORK,check=True)
    subprocess.run(['cmake','-G','Ninja','-S','.', '-B',d,'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_CXX_COMPILER=clang++',
        '-DCMAKE_CXX_FLAGS=-mavx2 -ffp-contract=off','-DCMAKE_EXE_LINKER_FLAGS='+probe.as_posix()+' -lws2_32',
        '-DPS2_VULKAN=ON','-DPS2_VULKAN_INCLUDE='+inc.as_posix(),'-DPS2_GENERATED='+gen.as_posix(),
        '-DPS2_GS_PCSX2=OFF','-DPS2_REQUIRE_SDL2=ON'],cwd=FORK,check=True)

if __name__=='__main__':configure()
