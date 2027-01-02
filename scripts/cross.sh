#!/bin/bash
set -euo pipefail
cd /tmp
unzip -q /in/source.zip -d src
unzip -q /in/nvk.zip -d sdk
export PATH="$DEVKITPRO/devkitA64/bin:$PATH"
python3 src/scripts/switch_bench.py gen-check src/generated/tf6
cmake -G Ninja -B build -S src \
  -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/Switch.cmake" -DCMAKE_BUILD_TYPE=Release \
  -DPS2_GENERATED=/tmp/src/generated/tf6 -DNVK_SDK=/tmp/sdk/portlibs/switch \
  -DPS2_VULKAN=ON -DPS2_DEKO3D=ON -DPS2_SWITCH_GPU_BACKEND="$1" \
  "-DSWITCH_TITLE=Thunder Force VI NX" -DSWITCH_VERSION=1.0.0-rc1 -DSWITCH_AUTHOR=Horraizer
grep -Fx "PS2_SWITCH_GPU_BACKEND:STRING=$1" build/CMakeCache.txt
render=OFF
if [ "$1" = dk3d ]; then render=ON; fi
grep -Fx "PS2_DEKO3D_RENDER:BOOL=$render" build/CMakeCache.txt
grep -q 'host/window.cpp' build/build.ninja
cp build/CMakeCache.txt /out/
ninja -C build -j "$2" ps2run_nro
python3 src/scripts/switch_bench.py start-check build/ps2run.elf
aarch64-none-elf-readelf -h build/ps2run.elf
cp build/ps2run.{elf,nro} /out/
