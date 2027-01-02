# Development notes

## Source layout

The project is a source adapter for a pinned upstream revision.
Run scripts/adapt.py once after checking out the upstream parent.
The adapter applies [runtime.patch](../scripts/runtime.patch) followed by
[runtime105.patch](../scripts/runtime105.patch).
The checked-out runtime is excluded from this repository.

| Location | Responsibility |
| --- | --- |
| scripts/translate.py | Validate the original disc and find EE entry points |
| scripts/r4.py, ggx.py and en_hook.inc | Generate VU recipes and apply text and projection changes locally |
| scripts/bench.py and r5.py | Record and check a local IOP profile |
| scripts/save78.py and tf6_save.hpp | Install the direct save hooks in the cross-build source archive |
| scripts/build.py and cross.sh | Assemble the private source tree and cross-compile for Switch |
| scripts/audit.py | Check NRO contents, AArch64 ELF symbols, game unit counts and DKSH modules |
| scripts/update.py | Verify local archives, profiles and the full SD layout |

The EE and VU programs are translated ahead of time. The IOP uses a
recorded set of compiled functions. The runtime continues to handle the
PS2 execution model, graphics, audio and device services. Direct saves
reuse the game's original packing and validation routines.

## Historical R90 localization and renderer

See [R90 changes](R90.md) for historical coverage. Current language changes
take effect on menu exit. See [release checks](RELEASE.md).
`scripts/ru88.json` contains localized strings. `scripts/ru88.py` maps
them to menu slots and `scripts/font89.py` draws the glyphs. The generator
in `scripts/r4.py` reads the local disc and builds the texture patches.
`scripts/save78.py` installs the language selection hooks in the local
source archive. The preference and the game save are independent.

The runtime patch includes the film text, cue detection and deko3d
palette changes. For a controlled GPU comparison, use `play88` and
`play87` on the same R90 executable and the same scene.

## R87 sources and local generation

- `scripts/vu_order.py` verifies and orders locally compiled VU1 functions
  so that file enumeration order cannot change the code layout.
- `scripts/buttons87.py` supplies the Switch button glyphs.
- `scripts/iop82.py` and `scripts/tf6_iop.hpp` handle PCM fast paths.
- `scripts/runtime.patch` includes the graphics changes, scheduler, FPS
  controls and native vibration output. Apply it with scripts/adapt.py.
- [R87 notes](R87.md) describe the changes since R80 and the boundaries
  of the host tests.

## R80 CPU changes

The adapter checks the translation before replacing known instruction
sequences in the private build copy. The original code remains available
for transfer edge cases, interrupt boundaries and exceptional vector
inputs. See [R80](R80.md) for the comparison scope. The quick profile
only changes renderer settings relative to quick79. Both run the same
CPU optimizations.

## R79 rendering changes

The texture cache retains the original bytes on the CPU for exact hit
verification. A separate stride field prevents a raw texture or a different
row layout from reusing the preformatted GPU copy. For full contiguous
PSMT8 transfers, the CPU applies the GS page layout once at insertion.
A small compute program copies that layout to the current VRAM address.
The renderer retains dispatch ordering. Partial rows, scaled, wrapped and
unaligned transfers use the original path.

TF6_IDS selects a specialized full-block loop. Both paths preserve the
identity of every block and the order of the page write stamps. TF6_PAGES
selects the new shader. Quick79 enables both. The quick profile disables
both for a comparison with the same AA and save behavior.

## Test scope

After applying the runtime patch, run the disc-free smoke test.

```powershell
py -3.12 -B scripts/smoke.py
```

With LLVM MinGW on PATH, run the caption and language tests in a
fresh directory. The first invocation uses the default preference.
The following runs select Russian, then English. The test checks
the glyphs, line widths and the set of recognized gameplay cues.

```powershell
clang++ -std=c++20 -Iupstream/switch/runtime/include scripts/locale88_test.cpp -o artifacts/locale90.exe
if ($LASTEXITCODE) { throw 'Locale test compilation failed' }
New-Item -ItemType Directory -Path artifacts/locale90 -ErrorAction Stop
Push-Location artifacts/locale90
try {
    ../locale90.exe en
    if ($LASTEXITCODE) { throw 'Default language failed' }
    foreach ($lang in @('ru', 'en')) {
        Set-Content -Path tf6-language.txt -Value $lang -Encoding ascii
        ../locale90.exe $lang
        if ($LASTEXITCODE) { throw 'Language test failed' }
    }
} finally {
    Pop-Location
}
```

After the first build with the local IOP profile, run the other host
tests in fresh output directories. The first one checks mapping at
different texture widths, transfer guards and per-block identity state
against the general path.

```powershell
ninja -C upstream/switch/build/tf6-vk ps2runtime
py -3.12 -B scripts/verify79.py r79-host
py -3.12 -B scripts/verify80.py r80-host
py -3.12 -B scripts/verify84.py r84-host
clang++ -std=c++20 -Iupstream/switch/runtime/include -Iupstream/switch/host scripts/controller87_test.cpp -o artifacts/controller87.exe
Remove-Item Env:TF6_FPS -ErrorAction SilentlyContinue
.\artifacts\controller87.exe
$env:TF6_FPS = '0'
.\artifacts\controller87.exe
$env:TF6_FPS = '1'
.\artifacts\controller87.exe
Remove-Item Env:TF6_FPS
```

The second test compares copy and vector state with the runtime,
including register updates, fallback behavior and preemption guards.
The third checks IOP CPU and RAM traces with and without block execution.
The controller test mocks the HID device calls and checks FPS defaults,
the stick chord and vibration routing. Use fresh output names for the
Python tests. Keep generated traces and sample inputs private.

The 0.7.9 development check also compared three short private Windows
Vulkan checkpoints with the new shader enabled and disabled. All 300
frame captures and the audio matched. The disc and checkpoints are
excluded. The Windows test uses SPIR-V. The Switch build embeds DKSH.

## Console profiling

Use the diagnostics launch file for diagnostics. Copy ps2run.log before the
next run and inspect it locally.

```powershell
py -3.12 -B scripts/log5.py artifacts/ps2run.log
```

The page counters distinguish bytes converted during cache insertion
from bytes uploaded to VRAM. Queue submission time is not frame time.
Mixed passes use a separate label because multiple shaders can run
within one measured pass. Diagnostic profiles themselves add CPU and
GPU work. Compare perceived performance using normal settings under the same clock policy.
