# Build R90 on Windows

Use a local Windows x64 PC with AVX2 and Vulkan support. The tested path
uses Git for Windows, Git Bash, Python 3.12, CMake, Ninja, LLVM MinGW,
WSL2 and Docker in WSL. Use a short, space-free ASCII path on a drive
visible under /mnt in WSL. Keep the ISO outside the source directory.

Use a fresh checkout for R90. The runtime patch and the generated
language pages changed since R87. A previous SD installation can be
updated separately after the build. See [R90 changes](R90.md).

## Inputs

Only the original Japanese PS2 release is supported. The build checks the
disc and boot program before translating them. Supply your own files.

| File | SHA-256 |
| --- | --- |
| ISO, 1902477312 bytes | `111fc8e7a472aa15305c7cb47b5da780bead2ea031de21ed05bc200984fa9568` |
| SLPM_550.96 | `6158fca347910b7947470af3757fe338825908bbd3e1a302477fda7e4a513144` |

Install Git in its default location. The adapter makes one local commit
inside the upstream checkout. If Git has no default author, run
`git -C upstream/switch config user.name "Local Builder"` and
`git -C upstream/switch config user.email "builder@example.invalid"`
after cloning the runtime and before running the adapter.

Ensure `python`, `py -3.12`, `cmake` and `ninja` are on PATH.
The text generator uses the locally installed Arial
Narrow Bold font at `C:/Windows/Fonts/ARIALNB.TTF`.

## Prepare the source

The following commands assume a working Docker daemon inside your WSL2
distribution. The Docker client in WSL must be able to bind mount your
Windows drive. Git Bash runs only the native setup and translation steps.

Run the commands below in PowerShell. Adjust the ISO location and set
TF6_DISTRO to the name shown by `wsl --list --quiet`. Keep these variables
in the same shell for all steps. Stop if any command reports an error.

```powershell
git clone -c core.autocrlf=false --branch v0.9.0 https://github.com/Horraizer/tf6_switch.git
Set-Location tf6_switch
$env:TF6_DISTRO = 'Ubuntu'
$iso = 'C:/Games/TF6.iso'
wsl -d $env:TF6_DISTRO --exec docker version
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

The translator checks your ISO, extracts the boot program and explores
the game locally to generate the EE code. Upstream setup downloads the
native dependencies. The next steps build the VU programs, generate
both language packs and configure the Windows Vulkan runner. Keep the
Windows session active during the automated IOP training run.

The wrapper refreshes VU and language data, checks the IOP profile and
runs training if it is missing. It then builds the Switch executable in
a container with networking disabled. Use `play88` for R90. The number
identifies the launch settings introduced in R88.

```powershell
py -3.12 -B scripts/translate.py $iso
py -3.12 -B scripts/r4.py
py -3.12 -B scripts/prepare_host.py
.\build.cmd --reuse --iso $iso --backend dk3d --profile play88 --jobs 8 --output artifacts/r90-deko
py -3.12 -B scripts/check.py
py -3.12 -B scripts/update.py deko
```

The `--reuse` option uses the game units just produced by
`translate.py`. Never point it at another release's generated files.
`scripts/check.py` checks the local inputs, profiles and log parser.
`scripts/update.py deko` audits the linked executable, checks the
package hashes and creates the small SD update. A successful run ends
with `Verified update TF6-r90-deko3d-update.zip` and its SHA-256.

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

Copy everything inside `artifacts/r90-deko/package/` to the SD root.

```text
switch/ps22switch/thunder-force-vi/
    thunder-force-vi.nro
    launch.txt
    disc.iso
    disc/SLPM_550.96
```

The small update in `artifacts/update-r90/` contains only the NRO and
launch file. It requires an existing installation. Keep all generated
game files, builds, training data and source.zip private. The update is
`artifacts/update-r90/TF6-r90-deko3d-update.zip`. Close the game and
back up the game folder. Extract the ZIP at the SD root, allowing both
files to be replaced. Keep `disc.iso`, the `disc` folder, any saves and
`tf6-language.txt`. See [language selection](../README.md#english-and-russian).

Launch from hbmenu in Application Mode. On a fresh installation, check
that English is selected, the FPS meter is hidden and both stick clicks
together toggle it. Switch to Russian, restart and check the menu again.

## Profiles

After running update.py, choose one file under
`artifacts/update-r90/profiles/<name>/launch.txt`, copy it next to the
NRO and restart. Use one profile at a time.

| Name | Behavior |
| --- | --- |
| play88 | R90 default with palette reuse, smoothing, optimized effects, native saves and hidden FPS meter |
| play87 | Same settings without palette reuse |
| particles86 | Particle cache with the general shader |
| fx85 | Direct particle reads without the R86 optimizations |
| quick79 | Earlier renderer settings without the R85 FX path |
| intro79 | Play the opening sequence with earlier renderer settings |
| measure90 | Gameplay optimizations plus CPU, IOP, VU and GPU diagnostics |
| gpu79 | Per-dispatch GPU timing on the earlier renderer |
| resident | Legacy virtual memory card for compatibility |

Use **play88** to restore normal settings. Diagnostic and older profiles
can start with the FPS display visible. Click both sticks together to
toggle it. The profile controls only the launch settings. All profiles
use the same R90 executable.

Legacy and direct saves are independent after the first import.
For a bug report, include the build version, profile, docked or handheld
mode, clocks, scene and observed fault. Review the log for private data
before sharing it. Never attach disc files or generated code.
