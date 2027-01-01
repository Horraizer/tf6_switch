# Build on Windows

Use a local Windows x64 PC with AVX2 and Vulkan support. The tested path
uses Git for Windows, Git Bash, Python 3.12, CMake, Ninja, LLVM MinGW,
WSL2 and Docker in WSL. Use a short, space-free ASCII path on a drive
visible under /mnt in WSL. Keep the ISO outside the source directory.

## Inputs

Only the original Japanese PS2 release is supported. The build checks the
disc and boot program before translating them. Supply your own files.

| File | SHA-256 |
| --- | --- |
| ISO, 1902477312 bytes | `111fc8e7a472aa15305c7cb47b5da780bead2ea031de21ed05bc200984fa9568` |
| SLPM_550.96 | `6158fca347910b7947470af3757fe338825908bbd3e1a302477fda7e4a513144` |

Install Git in its default location. Configure a local Git author identity
for the runtime patch commit. Ensure `python`, `py -3.12`, `cmake` and
`ninja` are on PATH. The text generator uses the locally installed Arial
Narrow Bold font at `C:/Windows/Fonts/ARIALNB.TTF`.

## Prepare the source

Run the commands below in PowerShell. Adjust the ISO location and set
TF6_DISTRO to the name shown by `wsl --list --quiet`. Keep these variables
in the same shell for all steps. Stop if any command reports an error.

```powershell
git clone -c core.autocrlf=false --branch v0.8.7 https://github.com/Horraizer/tf6_switch.git
Set-Location tf6_switch
$env:TF6_DISTRO = 'Ubuntu'
$iso = 'C:/Games/TF6.iso'
py -3.12 -m pip install Pillow==12.3.0
New-Item -ItemType Directory -Force artifacts
git clone -c core.autocrlf=false https://github.com/DevCrashDay/ps22switch.git upstream/switch
git -C upstream/switch switch -c tf6-nx f7b7c20483ada94bd8c04d3c471853e9f2730561
py -3.12 -B scripts/adapt.py
py -3.12 -B scripts/smoke.py
```

The patch step checks the exact parent, applies the runtime changes and
verifies the resulting Git tree before committing locally. The smoke test
requires no ISO, SDK or console. Run the rest only if you have the disc.

## SDK and compiler

The deko3d build still uses the NVK SDK package for port libraries and
headers. The scripts check the pinned SDK archive before use.

```powershell
Invoke-WebRequest 'https://github.com/mstorsjo/llvm-mingw/releases/download/20260908/llvm-mingw-20260908-ucrt-x86_64.zip' -OutFile artifacts/llvm.zip
Invoke-WebRequest 'https://github.com/DevCrashDay/OpenTrickyNX/releases/download/nvk-sdk/mesa-switch-nvk-sdk.zip' -OutFile artifacts/nvk.zip
if ((Get-FileHash artifacts/llvm.zip).Hash -ne '1bcf74d06b724aeecaa6412ca85f5b26fb1da770e7cdcefa9263c9c5c3ad34b6') { throw 'LLVM archive mismatch' }
if ((Get-FileHash artifacts/nvk.zip).Hash -ne '21ce635c10411bf243629df089cd76c1056e171ea0120c93c8c70b9acafa0353') { throw 'SDK archive mismatch' }
Expand-Archive -LiteralPath artifacts/llvm.zip -DestinationPath artifacts
$bin = (Resolve-Path artifacts/llvm-mingw-20260908-ucrt-x86_64/bin).Path
$env:Path = "$bin;$env:Path"
wsl -d $env:TF6_DISTRO --exec docker pull devkitpro/devkita64@sha256:1fc388c3a0d34bd2045a6dadcb1020e069d5f876a187fd705de14b4440c00282
```

## First build

The first step explores the supplied disc locally and generates code.
The original upstream setup fetches its native dependencies. The next
steps generate the VU and English patches and configure Windows Vulkan.
The build wrapper runs the offline IOP training pass if its validated
output is missing, then cross-compiles in a network-disabled container.

```powershell
py -3.12 -B scripts/translate.py $iso
py -3.12 -B scripts/r4.py
py -3.12 -B scripts/prepare_host.py
.\build.cmd --reuse --iso $iso --backend dk3d --profile play87 --jobs 8 --output artifacts/r87-deko
py -3.12 -B scripts/check.py
py -3.12 -B scripts/update.py deko
```

Here `--reuse` refers to the game units produced by translate.py above.
The first translation and IOP training are local, automated runs.
The translation step also prepares SDL2 in `upstream/switch/third_party/sdl2`.
If CMake reports missing SDL2 development files, run
`bash scripts/setup.sh --native-only` from inside `upstream/switch`
in Git Bash, then return to the project root and rerun prepare_host.py.
An IOP hash mismatch stops the build. Check the image revision, pinned tools and
training log. Do not disable the hash check.

The build also checks the seven input units used by the CPU adapter. If one
differs, check the translation revision and start from unmodified local
output. The build adds the CPU changes only to the private source ZIP.
For an older checkout, use a separate clean upstream clone at
the pinned commit. Keep the older installation for comparisons.

Every build needs a new output directory. The audit and update scripts
expect the exact output directory above. Move a previous build and update
folder aside before reusing those names. Check `cross.log` and
`manifest.json` for a successful build and a populated files map.

## SD layout

Copy everything inside `artifacts/r87-deko/package/` to the SD root.

```text
switch/ps22switch/thunder-force-vi/
    thunder-force-vi.nro
    launch.txt
    disc.iso
    disc/SLPM_550.96
```

The small update in `artifacts/update-r87/` contains only the NRO and
launch file. It requires an existing installation. Keep all generated
game files, builds, training data and source.zip private. The update is
`artifacts/update-r87/TF6-r87-deko3d-update.zip`. It changes both files,
including the setting that hides the FPS meter at startup.

## Profiles

After running update.py, choose one file under
`artifacts/update-r87/profiles/<name>/launch.txt`, copy it next to the
NRO and restart. Use one profile at a time.

| Name | Behavior |
| --- | --- |
| play87 | Normal gameplay, edge smoothing, optimized effects, native saves and hidden FPS meter |
| particles86 | Particle cache with the general shader |
| fx85 | Direct particle reads without the R86 optimizations |
| quick79 | Earlier renderer settings without the R85 FX path |
| intro79 | Play the opening sequence with earlier renderer settings |
| measure87 | Gameplay optimizations plus CPU, IOP, VU and GPU diagnostics |
| gpu79 | Per-dispatch GPU timing on the earlier renderer |
| resident | Legacy virtual memory card for compatibility |

Use **play87** to restore normal settings. Diagnostic and older profiles
can start with the FPS display visible. Click both sticks together to
toggle it. The profile controls only the launch settings. All profiles
use the same R87 executable.

Legacy and direct saves are independent after the first import.
For a bug report, include the build version, profile, docked or handheld
mode, clocks, scene and observed fault. Review the log for private data
before sharing it. Never attach disc files or generated code.
